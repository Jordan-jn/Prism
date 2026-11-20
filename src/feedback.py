"""User feedback (thumbs up / thumbs down) tracking for recommendation model iterations."""
from __future__ import annotations

from sqlalchemy.orm import Session
from .models import Feedback


def record_feedback(session: Session, user_id: int, item_id: int, thumbs: int, model_version: str) -> Feedback:
    """Record a user recommendation feedback (+1 for like, -1 for not for me)."""
    if thumbs not in (-1, 1):
        raise ValueError("Thumbs feedback must be either +1 or -1.")

    fb = session.query(Feedback).filter(
        Feedback.user_id == user_id,
        Feedback.item_id == item_id,
        Feedback.model_version == model_version,
    ).first()

    if fb:
        fb.thumbs = thumbs
    else:
        fb = Feedback(
            user_id=user_id,
            item_id=item_id,
            thumbs=thumbs,
            model_version=model_version,
        )
        session.add(fb)

    session.commit()
    return fb


def get_user_disliked_items(session: Session, user_id: int) -> set[int]:
    """Return set of item IDs that user gave a thumbs-down (-1) to."""
    dislikes = session.query(Feedback.item_id).filter(
        Feedback.user_id == user_id,
        Feedback.thumbs == -1,
    ).all()
    return {row[0] for row in dislikes}
