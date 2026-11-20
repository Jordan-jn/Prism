"""Tests for database initialization, relationships, constraints, and cascading."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import sessionmaker

from src.models import Base, User, Profile, Item, Tag, Rating, Feedback, ItemTag, UserTag
from src.db import _set_sqlite_pragma


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    # Enable foreign keys for in-memory SQLite
    from sqlalchemy import event
    from sqlalchemy.engine import Engine
    event.listen(engine, "connect", _set_sqlite_pragma)

    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    sess = Session()
    yield sess
    sess.close()


def test_cascade_delete_user(session):
    user = User(username="testuser", password_hash="dummyhash")
    session.add(user)
    session.flush()

    profile = Profile(user_id=user.id, description="Gamer")
    item = Item(domain="game", title="Zelda", description="Action RPG")
    session.add_all([profile, item])
    session.flush()

    rating = Rating(user_id=user.id, item_id=item.id, value=5)
    feedback = Feedback(user_id=user.id, item_id=item.id, thumbs=1, model_version="v1")
    session.add_all([rating, feedback])
    session.commit()

    assert session.query(User).count() == 1
    assert session.query(Rating).count() == 1
    assert session.query(Feedback).count() == 1

    # Delete user
    session.delete(user)
    session.commit()

    assert session.query(User).count() == 0
    assert session.query(Profile).count() == 0
    assert session.query(Rating).count() == 0
    assert session.query(Feedback).count() == 0


def test_rating_value_constraint(session):
    user = User(username="rater", password_hash="dummy")
    item = Item(domain="movie", title="Matrix")
    session.add_all([user, item])
    session.flush()

    # Valid rating 1-5
    valid_rating = Rating(user_id=user.id, item_id=item.id, value=5)
    session.add(valid_rating)
    session.commit()

    # Invalid rating > 5
    invalid_rating = Rating(user_id=user.id, item_id=item.id, value=6)
    session.add(invalid_rating)
    with pytest.raises(IntegrityError):
        session.commit()
    session.rollback()
