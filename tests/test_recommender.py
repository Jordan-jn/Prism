"""Tests for TF-IDF content-based recommendation logic."""
import pytest
import pandas as pd
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.models import Base, Item, User, Tag, ItemTag, UserTag, Rating, Feedback
from src.auth import register_user
from src.profile_service import add_rating, set_user_tags
from src.feedback import record_feedback
from src.recommender import Recommender


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    from src.db import _set_sqlite_pragma
    from sqlalchemy import event
    from sqlalchemy.engine import Engine
    event.listen(engine, "connect", _set_sqlite_pragma)

    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    sess = Session()

    # Pre-populate sample items into DB
    items = [
        Item(id=1, domain="game", title="Cyberpunk 2077", creator="CDPR", year=2020),
        Item(id=2, domain="movie", title="Blade Runner 2049", creator="Denis Villeneuve", year=2017),
        Item(id=3, domain="music", title="Synthwave Track", creator="Kavinsky", year=2013),
        Item(id=4, domain="game", title="Animal Crossing", creator="Nintendo", year=2020),
    ]
    sess.add_all(items)
    sess.commit()

    yield sess
    sess.close()


@pytest.fixture
def sample_items_df():
    data = [
        {"item_id": 1, "domain": "game", "title": "Cyberpunk 2077", "creator": "CDPR", "year": 2020, "description": "", "tags": "sci-fi action dark story-rich", "popularity": 100},
        {"item_id": 2, "domain": "movie", "title": "Blade Runner 2049", "creator": "Denis Villeneuve", "year": 2017, "description": "", "tags": "sci-fi atmospheric dark mystery", "popularity": 90},
        {"item_id": 3, "domain": "music", "title": "Synthwave Track", "creator": "Kavinsky", "year": 2013, "description": "", "tags": "electronic sci-fi energetic", "popularity": 80},
        {"item_id": 4, "domain": "game", "title": "Animal Crossing", "creator": "Nintendo", "year": 2020, "description": "", "tags": "cozy relaxing funny simulation", "popularity": 95},
    ]
    return pd.DataFrame(data)


def test_recommender_basic(session, sample_items_df):
    rec = Recommender(sample_items_df)
    user = register_user(session, "scifi_fan", "password123")

    # Empty user -> empty recommendations
    assert rec.recommend(session, user.id) == []

    # Give a rating to Cyberpunk 2077
    add_rating(session, user.id, 1, 5)

    # Recommendations should exclude rated item (Cyberpunk) and favor Blade Runner & Synthwave
    results = rec.recommend(session, user.id, k=5)
    assert len(results) > 0
    recommended_ids = [r["item_id"] for r in results]
    assert 1 not in recommended_ids  # Excluded
    assert 2 in recommended_ids      # Blade Runner (shared sci-fi, dark)


def test_recommender_domain_filter(session, sample_items_df):
    rec = Recommender(sample_items_df)
    user = register_user(session, "movie_only", "password123")
    add_rating(session, user.id, 1, 5)

    # Filter to only movies
    results = rec.recommend(session, user.id, domain="movie")
    for r in results:
        assert r["domain"] == "movie"


def test_recommender_thumbs_down_exclusion(session, sample_items_df):
    rec = Recommender(sample_items_df)
    user = register_user(session, "disliker", "password123")
    set_user_tags(session, user.id, ["sci-fi", "dark"])

    # Dislike Blade Runner (item 2)
    record_feedback(session, user.id, item_id=2, thumbs=-1, model_version="tfidf-v1")

    results = rec.recommend(session, user.id)
    recommended_ids = [r["item_id"] for r in results]
    assert 2 not in recommended_ids
