"""Tests for profile service: descriptions, user tags, ratings, and catalog search."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.models import Base, Item
from src.profile_service import (
    add_custom_item,
    add_rating,
    get_user_tags,
    list_ratings,
    remove_rating,
    search_items,
    set_description,
    set_user_tags,
)
from src.auth import register_user


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    sess = Session()
    yield sess
    sess.close()


def test_set_description_and_tags(session):
    user = register_user(session, "taste_tester", "password123")
    desc, tags, source = set_description(session, user.id, "I love scary horror games and dark atmosphere")
    assert "horror" in tags
    assert "dark" in tags

    saved_tags = get_user_tags(session, user.id)
    assert "horror" in saved_tags


def test_ratings_and_search(session):
    user = register_user(session, "rater1", "password123")
    item1 = Item(id=1, domain="game", title="Elden Ring", creator="FromSoft")
    item2 = Item(id=2, domain="movie", title="The Ring", creator="Gore Verbinski")
    session.add_all([item1, item2])
    session.commit()

    # Search
    results = search_items(session, "Ring")
    assert len(results) == 2

    # Add rating
    r = add_rating(session, user.id, item1.id, 5)
    assert r.value == 5

    # List ratings
    ratings = list_ratings(session, user.id)
    assert len(ratings) == 1
    assert ratings[0][0].title == "Elden Ring"
    assert ratings[0][1] == 5

    # Remove rating
    assert remove_rating(session, user.id, item1.id) is True
    assert len(list_ratings(session, user.id)) == 0


def test_add_custom_item(session):
    user = register_user(session, "custom_builder", "password123")
    item = add_custom_item(
        session=session,
        user_id=user.id,
        domain="game",
        title="Hollow Knight",
        creator="Team Cherry",
        tags=["dark", "atmospheric", "platformer"],
        rating=5,
        year=2017,
    )
    assert item.id is not None
    assert item.title == "Hollow Knight"
    assert len(item.item_tags) == 3

    # Check that rating was automatically created
    ratings = list_ratings(session, user.id, domain="game")
    assert len(ratings) == 1
    assert ratings[0][0].title == "Hollow Knight"
    assert ratings[0][1] == 5


def test_search_items_no_detached_error(session):
    item = Item(id=99, domain="game", title="Starfield", creator="Bethesda")
    session.add(item)
    session.commit()

    # Search and access attributes outside session
    results = search_items(session, "Star")
    session.close()  # Close session

    for r in results:
        # Accessing title outside session must not raise DetachedInstanceError
        assert r.title == "Starfield"
        assert r.creator == "Bethesda"


def test_onboarding_batch_ratings(session):
    user = register_user(session, "onboard_user", "password123")
    offsets = {"game": 100, "movie": 200, "music": 300}
    # Add 3 items per category as done during onboarding (F8)
    for domain, base_id in offsets.items():
        for i in range(1, 4):
            item_id = base_id + i
            item = Item(id=item_id, domain=domain, title=f"{domain.capitalize()} {i}", creator="Studio")
            session.add(item)
            add_rating(session, user.id, item_id, 5)
    session.commit()

    assert len(list_ratings(session, user.id, domain="game")) == 3
    assert len(list_ratings(session, user.id, domain="movie")) == 3
    assert len(list_ratings(session, user.id, domain="music")) == 3
    assert len(list_ratings(session, user.id)) == 9


def test_custom_item_input_validation(session):
    user = register_user(session, "validator_u", "password123")

    with pytest.raises(ValueError, match="Invalid domain"):
        add_custom_item(session, user.id, "podcast", "My Show", "Host", ["dark"], 5)

    with pytest.raises(ValueError, match="at most"):
        add_custom_item(session, user.id, "game", "A" * 151, "Studio", ["dark"], 5)

    with pytest.raises(ValueError, match="Release year"):
        add_custom_item(session, user.id, "movie", "Future Film", "Director", ["sci-fi"], 5, year=3000)


