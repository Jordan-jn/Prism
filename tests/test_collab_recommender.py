"""Unit and integration tests for SVD Collaborative Filtering (Feature F25)."""
import pandas as pd
import pytest
from sqlalchemy import create_engine, event
from sqlalchemy.orm import sessionmaker

from src.auth import register_user
from src.collab_recommender import CollaborativeRecommender
from src.feedback import record_feedback
from src.models import Base, Item
from src.profile_service import add_rating


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    from src.db import _set_sqlite_pragma

    event.listen(engine, "connect", _set_sqlite_pragma)
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    sess = Session()

    # Pre-populate items across all 3 domains
    items = [
        Item(id=1, domain="game", title="Cyberpunk 2077", creator="CDPR", year=2020),
        Item(id=2, domain="movie", title="Blade Runner 2049", creator="Denis Villeneuve", year=2017),
        Item(id=3, domain="music", title="Nightcall", creator="Kavinsky", year=2010),
        Item(id=4, domain="game", title="Animal Crossing", creator="Nintendo", year=2020),
        Item(id=5, domain="movie", title="My Neighbor Totoro", creator="Hayao Miyazaki", year=1988),
        Item(id=6, domain="music", title="Lo-Fi Chill", creator="Nujabes", year=2004),
        Item(id=7, domain="game", title="Obscure Unrated Game", creator="Indie", year=2023),
    ]
    sess.add_all(items)
    sess.commit()

    yield sess
    sess.close()


@pytest.fixture
def sample_items_df():
    # Intentionally blank tags to prove SVD learns strictly from ratings
    data = [
        {"item_id": 1, "domain": "game", "title": "Cyberpunk 2077", "creator": "CDPR", "year": 2020, "description": "", "tags": "", "popularity": 100},
        {"item_id": 2, "domain": "movie", "title": "Blade Runner 2049", "creator": "Denis Villeneuve", "year": 2017, "description": "", "tags": "", "popularity": 90},
        {"item_id": 3, "domain": "music", "title": "Nightcall", "creator": "Kavinsky", "year": 2010, "description": "", "tags": "", "popularity": 80},
        {"item_id": 4, "domain": "game", "title": "Animal Crossing", "creator": "Nintendo", "year": 2020, "description": "", "tags": "", "popularity": 95},
        {"item_id": 5, "domain": "movie", "title": "My Neighbor Totoro", "creator": "Hayao Miyazaki", "year": 1988, "description": "", "tags": "", "popularity": 85},
        {"item_id": 6, "domain": "music", "title": "Lo-Fi Chill", "creator": "Nujabes", "year": 2004, "description": "", "tags": "", "popularity": 75},
        {"item_id": 7, "domain": "game", "title": "Obscure Unrated Game", "creator": "Indie", "year": 2023, "description": "", "tags": "", "popularity": 10},
    ]
    return pd.DataFrame(data)


def _seed_crowd_ratings(sess):
    """Create two clear latent taste clusters purely via numeric ratings."""
    # Cluster A: Dark Sci-Fi lovers (items 1, 2, 3 = 5 stars; items 4, 5, 6 = 1 star)
    u1 = register_user(sess, "scifi_a", "password123")
    u2 = register_user(sess, "scifi_b", "password123")
    for u in (u1, u2):
        add_rating(sess, u.id, 1, 5)
        add_rating(sess, u.id, 2, 5)
        add_rating(sess, u.id, 3, 5)
        add_rating(sess, u.id, 4, 1)
        add_rating(sess, u.id, 5, 1)

    # Cluster B: Cozy lovers (items 4, 5, 6 = 5 stars; items 1, 2, 3 = 1 star)
    u3 = register_user(sess, "cozy_a", "password123")
    u4 = register_user(sess, "cozy_b", "password123")
    for u in (u3, u4):
        add_rating(sess, u.id, 4, 5)
        add_rating(sess, u.id, 5, 5)
        add_rating(sess, u.id, 6, 5)
        add_rating(sess, u.id, 1, 1)
        add_rating(sess, u.id, 2, 1)

    return u1, u2, u3, u4


def test_svd_cross_domain_recommendations_without_tags(session, sample_items_df):
    _seed_crowd_ratings(session)

    # Target user rates Cyberpunk 2077 (item 1) high, knows nothing about items 2 & 3
    target = register_user(session, "new_gamer", "password123")
    add_rating(session, target.id, 1, 5)

    cf = CollaborativeRecommender(items_df=sample_items_df, n_components=2, random_state=42)
    cf.fit(session)
    assert cf.is_fitted

    recs = cf.recommend(session, target.id, k=5)
    rec_ids = [r["item_id"] for r in recs]

    # Rated item excluded; Blade Runner (movie) and Nightcall (music) discovered purely from ratings
    assert 1 not in rec_ids
    assert 2 in rec_ids
    assert 3 in rec_ids
    assert rec_ids.index(2) < rec_ids.index(4) if 4 in rec_ids else True


def test_svd_cold_start_and_zero_overlap(session, sample_items_df):
    _seed_crowd_ratings(session)
    cold_user = register_user(session, "cold_user", "password123")

    cf = CollaborativeRecommender(items_df=sample_items_df, n_components=2, random_state=42)
    cf.fit(session)

    # 0 ratings -> empty list
    assert cf.recommend(session, cold_user.id) == []

    # Rating an isolated item nobody else rated -> still honest empty list
    add_rating(session, cold_user.id, 7, 5)
    cf.fit(session)
    assert cf.recommend(session, cold_user.id) == []
    diag = cf.get_user_diagnostic(session, cold_user.id)
    assert diag["user_rating_count"] == 1
    assert diag["crowd_overlap_count"] == 0


def test_svd_domain_filter_and_thumbs_down_exclusion(session, sample_items_df):
    _seed_crowd_ratings(session)
    target = register_user(session, "filter_tester", "password123")
    add_rating(session, target.id, 1, 5)

    cf = CollaborativeRecommender(items_df=sample_items_df, n_components=2, random_state=42)
    cf.fit(session)

    # Domain filter: only music
    music_recs = cf.recommend(session, target.id, domain="music", k=5)
    assert len(music_recs) >= 1
    assert all(r["domain"] == "music" for r in music_recs)
    assert music_recs[0]["item_id"] == 3

    # Thumbs-down on item 2 excludes it
    record_feedback(session, target.id, item_id=2, thumbs=-1, model_version="svd-cf-v1")
    recs_after = cf.recommend(session, target.id, k=5)
    assert 2 not in [r["item_id"] for r in recs_after]


def test_svd_similar_users_respects_privacy(session, sample_items_df):
    u1, u2, u3, _ = _seed_crowd_ratings(session)
    # Mark u2 private
    u2.is_public = False
    session.commit()

    target = register_user(session, "twin_seeker", "password123")
    add_rating(session, target.id, 1, 5)
    add_rating(session, target.id, 2, 5)

    cf = CollaborativeRecommender(items_df=sample_items_df, n_components=2, random_state=42)
    cf.fit(session)

    twins = cf.similar_users(session, target.id, k=5)
    twin_names = [t["username"] for t in twins]
    assert "scifi_a" in twin_names
    assert "scifi_b" not in twin_names  # private account must not appear
    assert twins[0]["username"] == "scifi_a"
