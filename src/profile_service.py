"""Profile and catalog services: descriptions, user tags, ratings, and item search."""
from __future__ import annotations

from typing import List, Optional, Tuple
from sqlalchemy import or_
from sqlalchemy.orm import Session

from .config import MAX_CUSTOM_ITEMS_PER_USER, MAX_CUSTOM_TITLE_CHARS, MAX_DESC_CHARS
from .models import Item, ItemTag, Profile, Rating, Tag, User, UserTag
from .tag_extraction import extract_tags
from .tags import validate_tags
import time

VALID_DOMAINS = {"game", "movie", "music"}


def add_custom_item(
    session: Session,
    user_id: int,
    domain: str,
    title: str,
    creator: str,
    tags: List[str],
    rating: int,
    year: Optional[int] = None,
) -> Item:
    """Add a custom user-defined item not present in the pre-loaded dataset.
    
    Attaches verified tags from the shared vocabulary and records the user's rating.
    """
    clean_domain = (domain or "").strip().lower()
    if clean_domain not in VALID_DOMAINS:
        raise ValueError("Invalid domain. Must be game, movie, or music.")

    clean_title = (title or "").strip()
    if not clean_title:
        raise ValueError("Item title cannot be empty.")
    if len(clean_title) > MAX_CUSTOM_TITLE_CHARS:
        raise ValueError(f"Item title must be at most {MAX_CUSTOM_TITLE_CHARS} characters.")

    clean_creator = (creator or "").strip()
    if len(clean_creator) > MAX_CUSTOM_TITLE_CHARS:
        raise ValueError(f"Creator name must be at most {MAX_CUSTOM_TITLE_CHARS} characters.")

    if year is not None and not (1900 <= int(year) <= 2030):
        raise ValueError("Release year must be between 1900 and 2030.")

    if not (1 <= rating <= 5):
        raise ValueError("Rating value must be between 1 and 5.")

    existing_custom_count = (
        session.query(Item)
        .filter(Item.source_id.like(f"custom_{user_id}_%"))
        .count()
    )
    if existing_custom_count >= MAX_CUSTOM_ITEMS_PER_USER:
        raise ValueError(f"Custom item limit reached ({MAX_CUSTOM_ITEMS_PER_USER} items per account).")

    valid_tags = validate_tags(tags)
    if not valid_tags:
        raise ValueError("Please select at least one valid tag for this item.")

    item = Item(
        domain=clean_domain,
        title=clean_title,
        creator=clean_creator,
        year=year,
        description=f"User-added {clean_domain}: {clean_title}",
        popularity=5.0,
        source_id=f"custom_{user_id}_{int(time.time())}",
    )
    session.add(item)
    session.flush()

    # Link tags
    for tag_name in valid_tags:
        tag = session.query(Tag).filter(Tag.name == tag_name).first()
        if not tag:
            tag = Tag(name=tag_name)
            session.add(tag)
            session.flush()
        session.add(ItemTag(item_id=item.id, tag_id=tag.id, weight=1.0, source="user_custom"))

    # Add rating
    session.add(Rating(user_id=user_id, item_id=item.id, value=rating))
    session.commit()
    return item


def set_description(session: Session, user_id: int, text: str) -> Tuple[str, List[str], str]:
    """Trim text to 500 chars, extract tags, save profile & user tags.
    
    Returns (cleaned_text, tags, source).
    """
    clean_text = (text or "").strip()[:MAX_DESC_CHARS]
    
    profile = session.query(Profile).filter(Profile.user_id == user_id).first()
    if not profile:
        profile = Profile(user_id=user_id, description=clean_text)
        session.add(profile)
    else:
        profile.description = clean_text

    # Extract tags
    tags, source = extract_tags(clean_text)
    set_user_tags(session, user_id, tags, source=source)
    session.commit()
    return clean_text, tags, source


def get_user_tags(session: Session, user_id: int) -> List[str]:
    """Get the list of tag names associated with the user profile."""
    user_tags = (
        session.query(Tag.name)
        .join(UserTag, UserTag.tag_id == Tag.id)
        .filter(UserTag.user_id == user_id)
        .order_by(Tag.name)
        .all()
    )
    return [t[0] for t in user_tags]


def set_user_tags(session: Session, user_id: int, tags: List[str], source: str = "user") -> List[str]:
    """Update user tags.
    - source='user': full replace (user manually chose these exact tags)
    - source='llm' / 'fallback' / 'demo': merge — add new tags without deleting existing ones
    """
    valid = validate_tags(tags)

    if source == "user":
        # Full replace — user explicitly chose these tags via the multiselect
        session.query(UserTag).filter(UserTag.user_id == user_id).delete()
        session.flush()
        for tag_name in valid:
            tag = session.query(Tag).filter(Tag.name == tag_name).first()
            if not tag:
                tag = Tag(name=tag_name)
                session.add(tag)
                session.flush()
            session.add(UserTag(user_id=user_id, tag_id=tag.id, weight=1.0, source=source))
        session.commit()
        return valid
    else:
        # Merge — LLM/fallback extraction should not wipe manually added tags
        existing_tag_names = set(
            t[0] for t in session.query(Tag.name)
            .join(UserTag, UserTag.tag_id == Tag.id)
            .filter(UserTag.user_id == user_id)
            .all()
        )
        for tag_name in valid:
            if tag_name in existing_tag_names:
                continue
            tag = session.query(Tag).filter(Tag.name == tag_name).first()
            if not tag:
                tag = Tag(name=tag_name)
                session.add(tag)
                session.flush()
            session.add(UserTag(user_id=user_id, tag_id=tag.id, weight=1.0, source=source))
        session.commit()
        return list(existing_tag_names | set(valid))


def add_rating(session: Session, user_id: int, item_id: int, value: int) -> Rating:
    """Add or update an item rating (1-5) for a user."""
    if not (1 <= value <= 5):
        raise ValueError("Rating value must be between 1 and 5.")

    item = session.query(Item).filter(Item.id == item_id).first()
    if not item:
        raise ValueError(f"Item {item_id} does not exist.")

    rating = session.query(Rating).filter(Rating.user_id == user_id, Rating.item_id == item_id).first()
    if rating:
        rating.value = value
    else:
        rating = Rating(user_id=user_id, item_id=item_id, value=value)
        session.add(rating)
    
    session.commit()
    return rating


def remove_rating(session: Session, user_id: int, item_id: int) -> bool:
    """Remove a rating for a given item."""
    rating = session.query(Rating).filter(Rating.user_id == user_id, Rating.item_id == item_id).first()
    if not rating:
        return False
    session.delete(rating)
    session.commit()
    return True


def list_ratings(session: Session, user_id: int, domain: Optional[str] = None) -> List[Tuple[Item, int]]:
    """List all rated items and their rating values for a user, optionally filtered by domain."""
    query = (
        session.query(Item, Rating.value)
        .join(Rating, Rating.item_id == Item.id)
        .filter(Rating.user_id == user_id)
    )
    if domain and domain.lower() != "all":
        query = query.filter(Item.domain == domain.lower())
    
    query = query.order_by(Rating.created_at.desc())
    return query.all()


def search_items(
    session: Session,
    query: str = "",
    domain: Optional[str] = None,
    tag: Optional[str] = None,
    limit: int = 100,
) -> List[Item]:
    """Search items by title, creator, domain, and optional mood/genre tag."""
    stmt = session.query(Item)
    if query and query.strip():
        q_str = f"%{query.strip()}%"
        stmt = stmt.filter(or_(Item.title.ilike(q_str), Item.creator.ilike(q_str)))

    if domain and domain.lower() != "all":
        stmt = stmt.filter(Item.domain == domain.lower())

    if tag and tag.lower() != "all":
        stmt = stmt.join(ItemTag, ItemTag.item_id == Item.id).join(Tag, Tag.id == ItemTag.tag_id).filter(Tag.name == tag.lower())

    return stmt.order_by(Item.popularity.desc()).limit(limit).all()


def get_item_tag_names(session: Session, item_id: int) -> List[str]:
    """Return all tag names attached to an item."""
    tags = (
        session.query(Tag.name)
        .join(ItemTag, ItemTag.tag_id == Tag.id)
        .filter(ItemTag.item_id == item_id)
        .all()
    )
    return [t[0] for t in tags]


def get_items_tag_names_batch(session: Session, item_ids: List[int]) -> dict[int, List[str]]:
    """Return a mapping of item_id -> list of tag names in a single batch query."""
    if not item_ids:
        return {}
    rows = (
        session.query(ItemTag.item_id, Tag.name)
        .join(Tag, Tag.id == ItemTag.tag_id)
        .filter(ItemTag.item_id.in_(item_ids))
        .all()
    )
    result = {iid: [] for iid in item_ids}
    for iid, tname in rows:
        result[iid].append(tname)
    return result

