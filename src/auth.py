"""Authentication, password hashing, signed session tokens, and account management."""
from __future__ import annotations

import hashlib
import hmac
import re
import threading
import time
from typing import Dict, List, Optional
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from sqlalchemy.orm import Session

from .config import ADMIN_DEFAULT_PASSWORD, MAX_PASSWORD_CHARS, get_session_secret
from .models import Profile, User

_hasher = PasswordHasher()
USERNAME_REGEX = re.compile(r"^[a-zA-Z0-9_.-]{3,30}$")

ADMIN_USERS = {"admin"}
SESSION_TOKEN_TTL_SECONDS = 7 * 24 * 3600
MAX_LOGIN_ATTEMPTS = 5
LOCKOUT_SECONDS = 30

_rate_lock = threading.Lock()
_failed_attempts: Dict[str, List[float]] = {}
_locked_until: Dict[str, float] = {}


def reset_rate_limiter() -> None:
    """Clear tracked login failures (used in tests)."""
    with _rate_lock:
        _failed_attempts.clear()
        _locked_until.clear()


def _check_rate_limit(key: str) -> None:
    now = time.monotonic()
    with _rate_lock:
        until = _locked_until.get(key, 0.0)
        if now < until:
            remaining = max(1, int(until - now) + 1)
            raise ValueError(f"Too many failed login attempts. Please wait {remaining} seconds.")
        elif key in _locked_until:
            del _locked_until[key]


def _record_failure(key: str) -> None:
    now = time.monotonic()
    with _rate_lock:
        recent = [ts for ts in _failed_attempts.get(key, []) if now - ts < LOCKOUT_SECONDS]
        recent.append(now)
        if len(recent) >= MAX_LOGIN_ATTEMPTS:
            _locked_until[key] = now + LOCKOUT_SECONDS
            _failed_attempts[key] = []
        else:
            _failed_attempts[key] = recent


def _clear_failures(key: str) -> None:
    with _rate_lock:
        _failed_attempts.pop(key, None)
        _locked_until.pop(key, None)


def sign_session_token(username: str, ttl_seconds: int = SESSION_TOKEN_TTL_SECONDS) -> str:
    """Create an HMAC-SHA256 signed session token for URL refresh persistence."""
    exp = int(time.time()) + ttl_seconds
    payload = f"{username}.{exp}"
    secret = get_session_secret().encode("utf-8")
    sig = hmac.new(secret, payload.encode("utf-8"), hashlib.sha256).hexdigest()
    return f"{payload}.{sig}"


def verify_session_token(token: Optional[str]) -> Optional[str]:
    """Verify an HMAC-signed session token and return username if valid & unexpired."""
    if not token or not isinstance(token, str):
        return None
    parts = token.rsplit(".", 2)
    if len(parts) != 3:
        return None
    username, exp_str, sig = parts
    if not username or not USERNAME_REGEX.match(username):
        return None
    try:
        exp = int(exp_str)
    except ValueError:
        return None
    if time.time() > exp:
        return None

    payload = f"{username}.{exp_str}"
    secret = get_session_secret().encode("utf-8")
    expected_sig = hmac.new(secret, payload.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(sig, expected_sig):
        return None
    return username


def is_admin_user(username: str) -> bool:
    """Check if the given username has administrative privileges."""
    return (username or "").strip().lower() in ADMIN_USERS


def ensure_admin_user(session: Session, default_password: Optional[str] = None) -> User:
    """Ensure the unified default admin account exists in the database."""
    pwd = default_password if default_password is not None else ADMIN_DEFAULT_PASSWORD
    admin = session.query(User).filter(User.username == "admin").first()
    if not admin:
        admin = User(
            username="admin",
            password_hash=hash_password(pwd),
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
    if not password or len(password) > MAX_PASSWORD_CHARS:
        return False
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
    """Validate password rules: 8 to 128 characters."""
    if not password or len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if len(password) > MAX_PASSWORD_CHARS:
        raise ValueError(f"Password must be at most {MAX_PASSWORD_CHARS} characters long.")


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
    """Authenticate a user by username and password with brute-force rate limiting.
    
    Returns User if successful. Raises ValueError with identical error message
    for non-existent user or invalid password to prevent user enumeration.
    """
    error_msg = "Invalid username or password."
    clean_username = (username or "").strip()
    if not clean_username or not password:
        raise ValueError(error_msg)

    rate_key = clean_username.lower()
    _check_rate_limit(rate_key)

    if len(password) > MAX_PASSWORD_CHARS:
        _record_failure(rate_key)
        raise ValueError(error_msg)

    user = session.query(User).filter(User.username == clean_username).first()
    if not user or not verify_password(user.password_hash, password):
        _record_failure(rate_key)
        raise ValueError(error_msg)

    _clear_failures(rate_key)
    return user


def delete_account(session: Session, user_id: int) -> bool:
    """Delete a user account and cascade delete all associated data."""
    user = session.query(User).filter(User.id == user_id).first()
    if not user:
        return False
    session.delete(user)
    session.commit()
    return True
