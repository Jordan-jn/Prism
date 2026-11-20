"""Content-based cross-domain recommendation engine using TF-IDF and Cosine Similarity."""
from __future__ import annotations

from typing import Any, Dict, List, Optional, Set
import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sqlalchemy.orm import Session

from .config import ITEMS_CSV
from .feedback import get_user_disliked_items
from .models import Item, ItemTag, Rating, Tag, User, UserTag


class Recommender:
    def __init__(self, items_df: Optional[pd.DataFrame] = None):
        """Initialize the recommender and precompute TF-IDF matrix for all items."""
        if items_df is None:
            self.items_df = pd.read_csv(ITEMS_CSV)
        else:
            self.items_df = items_df.copy()

        # Vectorizer preserves hyphens in 'sci-fi', 'hip-hop'
        self.vectorizer = TfidfVectorizer(token_pattern=r"\S+", lowercase=False)
        self.item_tags = self.items_df["tags"].fillna("").astype(str)
        self.item_matrix = self.vectorizer.fit_transform(self.item_tags)

        # Index lookup by item_id
        self.item_id_to_idx = {
            int(item_id): idx for idx, item_id in enumerate(self.items_df["item_id"])
        }

    def get_user_taste_tags(self, session: Session, user_id: int) -> Set[str]:
        """Collect all tags relevant to the user (positive ratings + description tags)."""
        tags: Set[str] = set()

        # 1. Tags from description
        desc_tags = (
            session.query(Tag.name)
            .join(UserTag, UserTag.tag_id == Tag.id)
            .filter(UserTag.user_id == user_id)
            .all()
        )
        tags.update(t[0] for t in desc_tags)

        # 2. Tags from liked items (rating >= 3)
        liked_item_ids = [
            r[0]
            for r in session.query(Rating.item_id)
            .filter(Rating.user_id == user_id, Rating.value >= 3)
            .all()
        ]
        for item_id in liked_item_ids:
            idx = self.item_id_to_idx.get(item_id)
            if idx is not None:
                tags.update(self.item_tags.iloc[idx].split())
            else:
                custom_item_tags = (
                    session.query(Tag.name)
                    .join(ItemTag, ItemTag.tag_id == Tag.id)
                    .filter(ItemTag.item_id == item_id)
                    .all()
                )
                tags.update(t[0] for t in custom_item_tags)

        return tags

    def recommend_for_profile(
        self,
        ratings: List[Tuple[int, float]],
        desc_tags: List[str],
        disliked_ids: Optional[Set[int]] = None,
        domain: Optional[str] = None,
        k: int = 10,
        min_score: float = 0.0,
        exclude_item_ids: Optional[Set[int]] = None,
        session: Optional[Session] = None,
    ) -> List[Dict[str, Any]]:
        """Generate recommendations directly from ratings and tags (ideal for evaluation & fast scoring)."""
        rated_item_ids = {r[0] for r in ratings}
        pos_ratings = [(r[0], r[1]) for r in ratings if r[1] >= 3]

        profile_notes = None
        if pos_ratings:
            vectors = []
            weights = []
            for item_id, val in pos_ratings:
                idx = self.item_id_to_idx.get(item_id)
                if idx is not None:
                    vectors.append(self.item_matrix[idx].toarray()[0])
                    weights.append(val)
                elif session is not None:
                    custom_tags = (
                        session.query(Tag.name)
                        .join(ItemTag, ItemTag.tag_id == Tag.id)
                        .filter(ItemTag.item_id == item_id)
                        .all()
                    )
                    if custom_tags:
                        tag_str = " ".join(t[0] for t in custom_tags)
                        vec = self.vectorizer.transform([tag_str]).toarray()[0]
                        vectors.append(vec)
                        weights.append(val)
            if vectors:
                profile_notes = np.average(vectors, axis=0, weights=weights).reshape(1, -1)

        profile_desc = None
        if desc_tags:
            profile_desc = self.vectorizer.transform([" ".join(desc_tags)])

        s_notes = (
            cosine_similarity(profile_notes, self.item_matrix)[0]
            if profile_notes is not None
            else None
        )
        s_desc = (
            cosine_similarity(profile_desc, self.item_matrix)[0]
            if profile_desc is not None
            else None
        )

        if s_notes is not None and s_desc is not None:
            alpha = min(len(pos_ratings) / 10.0, 1.0)
            final_scores = alpha * s_notes + (1.0 - alpha) * s_desc
        elif s_notes is not None:
            final_scores = s_notes
        elif s_desc is not None:
            final_scores = s_desc
        else:
            return []

        excluded_ids = set(rated_item_ids)
        if disliked_ids:
            excluded_ids |= set(disliked_ids)
        if exclude_item_ids:
            excluded_ids |= set(exclude_item_ids)

        user_taste_tags = set(desc_tags)
        for item_id, _ in pos_ratings:
            idx = self.item_id_to_idx.get(item_id)
            if idx is not None:
                user_taste_tags.update(self.item_tags.iloc[idx].split())

        ranked_indices = np.argsort(final_scores)[::-1]
        target_domain = domain.lower() if domain and domain.lower() != "all" else None
        results: List[Dict[str, Any]] = []
        creator_counts: Dict[str, int] = {}

        for idx in ranked_indices:
            row = self.items_df.iloc[idx]
            item_id = int(row["item_id"])

            if item_id in excluded_ids:
                continue

            if target_domain and row["domain"] != target_domain:
                continue

            score = float(final_scores[idx])
            if score <= 0.0 or score < min_score:
                continue

            creator = str(row["creator"]) if pd.notna(row["creator"]) else ""
            if creator:
                if creator_counts.get(creator, 0) >= 2:
                    continue
                creator_counts[creator] = creator_counts.get(creator, 0) + 1

            item_tag_set = set(str(row["tags"]).split())
            shared = sorted(list(item_tag_set & user_taste_tags))

            results.append({
                "item_id": item_id,
                "domain": row["domain"],
                "title": row["title"],
                "creator": creator,
                "year": int(row["year"]) if pd.notna(row["year"]) else None,
                "description": str(row["description"]),
                "score": round(score, 4),
                "shared_tags": shared,
                "all_tags": sorted(list(item_tag_set)),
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
        min_score: float = 0.0,
    ) -> List[Dict[str, Any]]:
        """Generate top-K recommendations across domains.
        
        Combines ratings profile and taste description profile with dynamic weighting alpha.
        """
        user_ratings = (
            session.query(Rating.item_id, Rating.value)
            .filter(Rating.user_id == user_id)
            .all()
        )
        desc_tags = (
            session.query(Tag.name)
            .join(UserTag, UserTag.tag_id == Tag.id)
            .filter(UserTag.user_id == user_id)
            .all()
        )
        desc_tag_names = [t[0] for t in desc_tags]
        disliked_ids = get_user_disliked_items(session, user_id)

        return self.recommend_for_profile(
            ratings=user_ratings,
            desc_tags=desc_tag_names,
            disliked_ids=disliked_ids,
            domain=domain,
            k=k,
            min_score=min_score,
            session=session,
        )

    def similar_users(self, session: Session, user_id: int, k: int = 3) -> List[Dict[str, Any]]:
        """Find other users with similar taste based on tag overlap (P2 feature)."""
        current_tags = self.get_user_taste_tags(session, user_id)
        if not current_tags:
            return []

        other_users = (
            session.query(User)
            .filter(User.id != user_id, User.is_public == True)
            .limit(200)
            .all()
        )

        matches = []
        for other in other_users:
            other_tags = self.get_user_taste_tags(session, other.id)
            if not other_tags:
                continue
            intersection = current_tags & other_tags
            union = current_tags | other_tags
            jaccard = len(intersection) / len(union) if union else 0.0
            if jaccard > 0:
                matches.append({
                    "user_id": other.id,
                    "username": other.username,
                    "similarity": round(jaccard, 3),
                    "shared_tags": sorted(list(intersection)),
                })

        matches.sort(key=lambda x: x["similarity"], reverse=True)
        return matches[:k]
