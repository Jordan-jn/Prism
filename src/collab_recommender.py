"""Collaborative filtering recommendation engine using Matrix Factorization (TruncatedSVD).

Implements Feature F25 (Priority P3): learns latent user and item taste vectors
directly from the sparse User x Item rating matrix without reading tags or synopses.
"""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Set, Tuple
import numpy as np
import pandas as pd
from scipy.sparse import csr_matrix
from sklearn.decomposition import TruncatedSVD
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from .config import ITEMS_CSV
from .feedback import get_user_disliked_items
from .models import Item, ItemTag, Rating, Tag, User


class CollaborativeRecommender:
    """Latent-factor collaborative filtering recommender backed by TruncatedSVD."""

    def __init__(
        self,
        items_df: Optional[pd.DataFrame] = None,
        n_components: int = 16,
        neutral_point: float = 2.5,
        random_state: int = 42,
    ):
        """Configure SVD hyperparameters and load catalog metadata for lookup."""
        if items_df is None:
            self.items_df = pd.read_csv(ITEMS_CSV)
        else:
            self.items_df = items_df.copy()

        self.n_components = n_components
        self.neutral_point = neutral_point
        self.random_state = random_state

        # Fast metadata lookup keyed by item_id
        self.item_meta: Dict[int, Dict[str, Any]] = {}
        for _, row in self.items_df.iterrows():
            iid = int(row["item_id"])
            tags_str = str(row["tags"]) if pd.notna(row.get("tags")) else ""
            self.item_meta[iid] = {
                "item_id": iid,
                "domain": str(row["domain"]),
                "title": str(row["title"]),
                "creator": str(row["creator"]) if pd.notna(row.get("creator")) else "",
                "year": int(row["year"]) if pd.notna(row.get("year")) else None,
                "description": str(row["description"]) if pd.notna(row.get("description")) else "",
                "all_tags": sorted(tags_str.split()) if tags_str else [],
            }

        self.svd: Optional[TruncatedSVD] = None
        self.user_ids: List[int] = []
        self.item_ids: List[int] = []
        self.user_id_to_row: Dict[int, int] = {}
        self.item_id_to_col: Dict[int, int] = {}
        self.item_rating_counts: Dict[int, int] = {}
        self.user_rated_sets: Dict[int, Set[int]] = {}
        self.user_factors: Optional[np.ndarray] = None
        self.item_factors: Optional[np.ndarray] = None
        self.actual_components: int = 0
        self.explained_variance: float = 0.0
        self.n_ratings: int = 0
        self.is_fitted: bool = False

    def fit(self, session: Session) -> "CollaborativeRecommender":
        """Load all ratings (and any newly added DB items) from SQLite and train SVD."""
        # Include any custom/admin DB items missing from items.csv snapshot
        db_items = session.query(Item).all()
        missing_ids = [it.id for it in db_items if it.id not in self.item_meta]
        db_tags_map: Dict[int, List[str]] = {}
        if missing_ids:
            tag_rows = (
                session.query(ItemTag.item_id, Tag.name)
                .join(Tag, Tag.id == ItemTag.tag_id)
                .filter(ItemTag.item_id.in_(missing_ids))
                .all()
            )
            for iid, tname in tag_rows:
                db_tags_map.setdefault(iid, []).append(tname)

        for it in db_items:
            if it.id not in self.item_meta:
                self.item_meta[it.id] = {
                    "item_id": it.id,
                    "domain": it.domain,
                    "title": it.title,
                    "creator": it.creator or "",
                    "year": it.year,
                    "description": it.description or "",
                    "all_tags": sorted(db_tags_map.get(it.id, [])),
                }

        rating_rows = session.query(Rating.user_id, Rating.item_id, Rating.value).all()
        clean_ratings = [(int(u), int(i), float(v)) for u, i, v in rating_rows]
        return self.fit_from_ratings(clean_ratings)

    def fit_from_ratings(
        self, ratings: List[Tuple[int, int, float]]
    ) -> "CollaborativeRecommender":
        """Fit TruncatedSVD directly on a list of (user_id, item_id, rating_value) tuples."""
        self.n_ratings = len(ratings)
        if not ratings:
            self.is_fitted = False
            return self

        self.user_ids = sorted({u for u, _, _ in ratings})
        self.item_ids = sorted({i for _, i, _ in ratings})
        n_users = len(self.user_ids)
        n_items = len(self.item_ids)

        if n_users < 2 or n_items < 2:
            self.is_fitted = False
            return self

        self.user_id_to_row = {u: idx for idx, u in enumerate(self.user_ids)}
        self.item_id_to_col = {i: idx for idx, i in enumerate(self.item_ids)}

        self.item_rating_counts = {}
        self.user_rated_sets = {u: set() for u in self.user_ids}

        row_idx: List[int] = []
        col_idx: List[int] = []
        values: List[float] = []

        for u, i, val in ratings:
            row_idx.append(self.user_id_to_row[u])
            col_idx.append(self.item_id_to_col[i])
            # Shift around neutral midpoint so 1-2★ are negative, 3-5★ are positive, unrated=0
            values.append(float(val) - self.neutral_point)
            self.item_rating_counts[i] = self.item_rating_counts.get(i, 0) + 1
            self.user_rated_sets[u].add(i)

        rating_matrix = csr_matrix(
            (values, (row_idx, col_idx)),
            shape=(n_users, n_items),
            dtype=np.float64,
        )

        # TruncatedSVD requires n_components < min(n_samples, n_features)
        actual_k = min(self.n_components, min(n_users, n_items) - 1)
        if actual_k < 1:
            self.is_fitted = False
            return self

        self.actual_components = actual_k
        self.svd = TruncatedSVD(n_components=actual_k, random_state=self.random_state)
        self.user_factors = self.svd.fit_transform(rating_matrix)
        self.item_factors = self.svd.components_
        self.explained_variance = float(np.sum(self.svd.explained_variance_ratio_))
        self.is_fitted = True
        return self

    def _project_user_ratings(
        self, ratings: List[Tuple[int, float]]
    ) -> Tuple[Optional[np.ndarray], int]:
        """Fold a user's ratings into the learned k-dimensional SVD latent space."""
        if not self.is_fitted or self.item_factors is None:
            return None, 0

        vec = np.zeros(len(self.item_ids), dtype=np.float64)
        matched = 0
        for item_id, val in ratings:
            col = self.item_id_to_col.get(int(item_id))
            if col is not None:
                vec[col] = float(val) - self.neutral_point
                matched += 1

        if matched == 0:
            return None, 0

        z_u = vec @ self.item_factors.T
        if float(np.linalg.norm(z_u)) < 1e-6:
            return None, matched
        return z_u, matched

    def recommend_for_ratings(
        self,
        ratings: List[Tuple[int, float]],
        disliked_ids: Optional[Set[int]] = None,
        domain: Optional[str] = None,
        k: int = 10,
        min_score: float = 0.01,
        exclude_item_ids: Optional[Set[int]] = None,
    ) -> List[Dict[str, Any]]:
        """Predict top-K unrated items for a user's ratings via SVD latent reconstruction."""
        if not self.is_fitted or self.item_factors is None or not ratings:
            return []

        z_u, _ = self._project_user_ratings(ratings)
        if z_u is None:
            return []

        pred_scores = (z_u @ self.item_factors).ravel()

        excluded_ids = {int(r[0]) for r in ratings}
        if disliked_ids:
            excluded_ids |= set(disliked_ids)
        if exclude_item_ids:
            excluded_ids |= set(exclude_item_ids)

        target_domain = domain.lower() if domain and domain.lower() != "all" else None
        ranked_cols = np.argsort(pred_scores)[::-1]

        results: List[Dict[str, Any]] = []
        creator_counts: Dict[str, int] = {}

        for col in ranked_cols:
            item_id = self.item_ids[int(col)]
            if item_id in excluded_ids:
                continue

            score = float(pred_scores[int(col)])
            if score <= 0.0 or score < min_score:
                continue

            meta = self.item_meta.get(item_id)
            if meta is None:
                continue

            if target_domain and meta["domain"] != target_domain:
                continue

            creator = meta["creator"]
            if creator:
                if creator_counts.get(creator, 0) >= 2:
                    continue
                creator_counts[creator] = creator_counts.get(creator, 0) + 1

            results.append({
                "item_id": item_id,
                "domain": meta["domain"],
                "title": meta["title"],
                "creator": creator,
                "year": meta["year"],
                "description": meta["description"],
                "score": round(score, 4),
                "shared_tags": [],
                "all_tags": meta["all_tags"],
                "crowd_ratings": self.item_rating_counts.get(item_id, 0),
                "model_type": "svd",
            })

            if len(results) >= k:
                break

        return results

    def recommend(
        self,
        session: Session,
        user_id: int,
        domain: Optional[str] = None,
        k: int = 10,
        min_score: float = 0.01,
    ) -> List[Dict[str, Any]]:
        """Generate latent collaborative filtering top-K recommendations for a user."""
        user_ratings = [
            (int(iid), float(val))
            for iid, val in session.query(Rating.item_id, Rating.value)
            .filter(Rating.user_id == user_id)
            .all()
        ]
        disliked_ids = get_user_disliked_items(session, user_id)

        return self.recommend_for_ratings(
            ratings=user_ratings,
            disliked_ids=disliked_ids,
            domain=domain,
            k=k,
            min_score=min_score,
        )

    def similar_users(
        self, session: Session, user_id: int, k: int = 10
    ) -> List[Dict[str, Any]]:
        """Find public users with closest latent taste vector in the SVD factor space."""
        if not self.is_fitted or self.user_factors is None:
            return []

        user_ratings = [
            (int(iid), float(val))
            for iid, val in session.query(Rating.item_id, Rating.value)
            .filter(Rating.user_id == user_id)
            .all()
        ]
        z_u, _ = self._project_user_ratings(user_ratings)
        if z_u is None:
            return []

        current_rated_ids = {iid for iid, _ in user_ratings}
        public_users = (
            session.query(User.id, User.username)
            .filter(User.id != user_id, User.is_public == True)
            .all()
        )
        public_map = {int(uid): str(uname) for uid, uname in public_users}

        sims = cosine_similarity(z_u.reshape(1, -1), self.user_factors)[0]
        ranked_rows = np.argsort(sims)[::-1]

        matches: List[Dict[str, Any]] = []
        for row_idx in ranked_rows:
            other_id = self.user_ids[int(row_idx)]
            if other_id not in public_map:
                continue
            sim = float(sims[int(row_idx)])
            if sim <= 0.0:
                continue

            other_rated = self.user_rated_sets.get(other_id, set())
            common_count = len(current_rated_ids & other_rated)
            matches.append({
                "user_id": other_id,
                "username": public_map[other_id],
                "similarity": round(sim, 3),
                "common_ratings": common_count,
                "shared_tags": [],
            })
            if len(matches) >= k:
                break

        return matches

    def get_user_diagnostic(self, session: Session, user_id: int) -> Dict[str, Any]:
        """Return model training stats and overlap diagnostics for UI messaging."""
        user_ratings = (
            session.query(Rating.item_id)
            .filter(Rating.user_id == user_id)
            .all()
        )
        rated_ids = [int(r[0]) for r in user_ratings]
        overlap_count = sum(
            1 for iid in rated_ids if self.item_rating_counts.get(iid, 0) >= 2
        )
        return {
            "user_rating_count": len(rated_ids),
            "crowd_overlap_count": overlap_count,
            "is_fitted": self.is_fitted,
            "n_users": len(self.user_ids),
            "n_items": len(self.item_ids),
            "n_ratings": self.n_ratings,
            "n_components": self.actual_components,
            "explained_variance": round(self.explained_variance, 3),
        }
