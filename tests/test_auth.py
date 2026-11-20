"""Tests for password hashing, input validation, and user authentication."""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from src.models import Base
from src.auth import (
    hash_password,
    verify_password,
    validate_username,
    validate_password,
    register_user,
    authenticate,
    delete_account,
    is_admin_user,
    ensure_admin_user,
)


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    sess = Session()
    yield sess
    sess.close()


def test_password_hashing():
    pwd = "SuperSecretPassword123"
    hashed = hash_password(pwd)
    assert hashed != pwd
    assert verify_password(hashed, pwd) is True
    assert verify_password(hashed, "WrongPassword") is False


def test_username_validation():
    validate_username("valid_user-123")
    validate_username("abc")
    with pytest.raises(ValueError):
        validate_username("ab")  # Too short (< 3)
    with pytest.raises(ValueError):
        validate_username("invalid username with spaces")
    with pytest.raises(ValueError):
        validate_username("user@invalid#char")


def test_password_validation():
    validate_password("12345678")
    with pytest.raises(ValueError):
        validate_password("1234567")  # Too short (< 8)


def test_registration_and_auth(session):
    user = register_user(session, "jordan_dev", "password123")
    assert user.id is not None
    assert user.profile is not None

    # Duplicate registration
    with pytest.raises(ValueError, match="already taken"):
        register_user(session, "jordan_dev", "differentpassword123")

    # Successful authentication
    authenticated = authenticate(session, "jordan_dev", "password123")
    assert authenticated.id == user.id

    # Failed authentication (wrong password) -> generic error message
    with pytest.raises(ValueError, match="Invalid username or password."):
        authenticate(session, "jordan_dev", "wrongpass")

    # Failed authentication (wrong user) -> same error message
    with pytest.raises(ValueError, match="Invalid username or password."):
        authenticate(session, "nonexistent_user", "password123")


def test_delete_account(session):
    user = register_user(session, "to_delete", "password123")
    assert delete_account(session, user.id) is True
    assert delete_account(session, 999999) is False


def test_admin_user_privileges(session):
    assert is_admin_user("admin") is True
    assert is_admin_user("ADMIN") is True
    assert is_admin_user("jordan") is False
    assert is_admin_user("scifi_user_1") is False

    admin = ensure_admin_user(session, default_password="adminpassword123")
    assert admin.username == "admin"
    assert verify_password(admin.password_hash, "adminpassword123") is True
