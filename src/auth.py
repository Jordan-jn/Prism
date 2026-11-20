"""Authentication, password hashing, and user account management."""
from __future__ import annotations

import re
from typing import Optional
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy.orm import Session

from .models import Profile, User

_hasher = PasswordHasher()
USERNAME_REGEX = re.compile(r"^[a-zA-Z0-9_.-]{3,30}$")


ADMIN_USERS = {"admin"}


def is_admin_user(username: str) -> bool:
    """Check if the given username has administrative privileges."""
    return (username or "").strip().lower() in ADMIN_USERS


def ensure_admin_user(session: Session, default_password: str = "admin123") -> User:
    """Ensure the unified default admin account exists in the database."""
    admin = session.query(User).filter(User.username == "admin").first()
    if not admin:
        admin = User(
            username="admin",
            password_hash=hash_password(default_password),
            email="admin@prism.local",
            is_public=True,
            is_demo=False,
        )
        session.add(admin)
        session.flush()
        profile = Profile(user_id=admin.id, description="PRISM System Administrator")
        session.add(profile)
        session.commit()
    return admin


def hash_password(password: str) -> str:
    """Hash a clear-text password using Argon2id with salt."""
    return _hasher.hash(password)


def verify_password(hash_str: str, password: str) -> bool:
    """Verify that a password matches an Argon2 hash."""
    try:
        return _hasher.verify(hash_str, password)
    except VerifyMismatchError:
        return False
    except Exception:
        return False


def validate_username(username: str) -> None:
    """Validate username rules: 3-30 chars, alphanumeric or _ . -"""
    if not username or not USERNAME_REGEX.match(username):
        raise ValueError("Username must be 3-30 characters long and contain only letters, numbers, '_', '.', or '-'.")


def validate_password(password: str) -> None:
    """Validate password rules: at least 8 characters."""
    if not password or len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")


def register_user(session: Session, username: str, password: str, email: Optional[str] = None) -> User:
    """Register a new user with hashed password and empty profile."""
    username = (username or "").strip()
    validate_username(username)
    validate_password(password)

    # Check uniqueness
    existing = session.query(User).filter(User.username.ilike(username)).first()
    if existing:
        raise ValueError(f"Username '{username}' is already taken.")

    pwd_hash = hash_password(password)
    user = User(
        username=username,
        password_hash=pwd_hash,
        email=email.strip() if email and email.strip() else None,
        is_public=True,
        is_demo=False,
    )
    session.add(user)
    session.flush()

    # Automatically create user profile
    profile = Profile(user_id=user.id, description="")
    session.add(profile)
    session.commit()
    return user


def authenticate(session: Session, username: str, password: str) -> User:
    """Authenticate a user by username and password.
    
    Returns User if successful. Raises ValueError with identical error message
    for non-existent user or invalid password to prevent user enumeration.
    """
    error_msg = "Invalid username or password."
    if not username or not password:
        raise ValueError(error_msg)

    user = session.query(User).filter(User.username == username.strip()).first()
    if not user:
        raise ValueError(error_msg)

    if not verify_password(user.password_hash, password):
        raise ValueError(error_msg)

    return user


def delete_account(session: Session, user_id: int) -> bool:
    """Delete a user account and cascade delete all associated data."""
    user = session.query(User).filter(User.id == user_id).first()
    if not user:
        return False
    session.delete(user)
    session.commit()
    return True
