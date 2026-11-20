"""
Demo data seeder — creates 10 realistic user personas with tags and ratings.

Run once:
    python -m src.demo_data

Safe to re-run: skips users that already exist.
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

# Make sure src/ imports work when run directly
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.auth import hash_password
from src.db import get_session, init_db, load_items
from src.models import Profile, Rating, Tag, User, UserTag
from src.profile_service import search_items

random.seed(42)

# ── 10 personas ───────────────────────────────────────────────────────────────
# Each has a name, tags, and which domain/tag combos they rate items from.
PERSONAS: list[dict] = [
    {
        "username": "alex_scifi",
        "description": "Huge sci-fi fan across all media. Love space operas, futuristic games, and electronic soundscapes.",
        "tags": ["sci-fi", "action", "adventure", "futuristic", "electronic"],
        "rates": [("game", "sci-fi", 5), ("movie", "sci-fi", 5), ("music", "electronic", 4)],
    },
    {
        "username": "luna_horror",
        "description": "Horror and psychological thriller enthusiast. The darker and more atmospheric the better.",
        "tags": ["horror", "dark", "atmospheric", "psychological", "tension"],
        "rates": [("game", "horror", 5), ("movie", "horror", 5), ("game", "dark", 4)],
    },
    {
        "username": "marco_rpg",
        "description": "RPG lover with a taste for epic fantasy stories, orchestral music, and adventure films.",
        "tags": ["rpg", "fantasy", "story-rich", "adventure", "epic", "orchestral"],
        "rates": [("game", "rpg", 5), ("movie", "fantasy", 5), ("music", "orchestral", 5)],
    },
    {
        "username": "yuki_cozy",
        "description": "All about cozy, relaxing experiences. Wholesome games, feel-good movies, acoustic music.",
        "tags": ["cozy", "relaxing", "wholesome", "acoustic", "feel-good"],
        "rates": [("game", "cozy", 5), ("movie", "feel-good", 4), ("music", "acoustic", 5)],
    },
    {
        "username": "dev_action",
        "description": "Non-stop action. Fast-paced shooters, blockbuster action films, energetic hip-hop.",
        "tags": ["action", "fps", "energetic", "competitive", "hip-hop"],
        "rates": [("game", "action", 5), ("movie", "action", 5), ("music", "hip-hop", 4)],
    },
    {
        "username": "nia_indie",
        "description": "Indie everything. Artistic games, arthouse films, lo-fi and indie music.",
        "tags": ["indie", "atmospheric", "artistic", "melancholic", "lo-fi"],
        "rates": [("game", "indie", 5), ("movie", "atmospheric", 4), ("music", "lo-fi", 5)],
    },
    {
        "username": "sara_thriller",
        "description": "Mystery and thriller addict. Love puzzle games, crime films, and dark ambient music.",
        "tags": ["mystery", "psychological", "dark", "atmospheric", "puzzle"],
        "rates": [("game", "mystery", 5), ("movie", "psychological", 5), ("music", "dark", 4)],
    },
    {
        "username": "tom_sports",
        "description": "Sports games, action comedies, and high-energy pop and hip-hop music.",
        "tags": ["sports", "action", "competitive", "energetic", "pop"],
        "rates": [("game", "sports", 5), ("movie", "action", 4), ("music", "pop", 5)],
    },
    {
        "username": "zara_romance",
        "description": "Romance films, story-driven games with emotional arcs, and soul or R&B music.",
        "tags": ["romance", "emotional", "story-rich", "drama", "soul"],
        "rates": [("movie", "romance", 5), ("game", "story-rich", 4), ("music", "soul", 5)],
    },
    {
        "username": "kai_electronic",
        "description": "Electronic music obsessive. Rhythm games, cyberpunk aesthetics, synthwave.",
        "tags": ["electronic", "futuristic", "energetic", "cyberpunk", "synthwave"],
        "rates": [("music", "electronic", 5), ("game", "futuristic", 5), ("music", "synthwave", 4)],
    },
]

DEMO_PASSWORD = "Demo1234!"  # same password for all demo accounts


def seed_demo_users() -> None:
    """Create all demo personas in the database. Skips existing usernames."""
    init_db()
    load_items()

    created = 0
    skipped = 0

    with get_session() as sess:
        for persona in PERSONAS:
            uname = persona["username"]

            # Skip if already exists
            existing = sess.query(User).filter(User.username == uname).first()
            if existing:
                print(f"  skip  {uname} (already exists)")
                skipped += 1
                continue

            # ── Create user ───────────────────────────────────────────────
            user = User(
                username=uname,
                password_hash=hash_password(DEMO_PASSWORD),
                is_public=True,
                is_demo=True,
            )
            sess.add(user)
            sess.flush()  # get user.id

            # ── Profile description ───────────────────────────────────────
            profile = Profile(user_id=user.id, description=persona["description"])
            sess.add(profile)

            # ── User tags ─────────────────────────────────────────────────
            for tag_name in persona["tags"]:
                tag = sess.query(Tag).filter(Tag.name == tag_name).first()
                if tag:
                    sess.add(UserTag(user_id=user.id, tag_id=tag.id,
                                     weight=1.0, source="demo"))

            # ── Ratings — search items matching each (domain, tag) pair ──
            rated_ids: set[int] = set()
            for domain, tag_name, stars in persona["rates"]:
                # find up to 6 popular items in that domain with that tag
                items = search_items(sess, domain=domain, tag=tag_name, limit=20)
                # pick up to 5 at random so different personas have variety
                picks = random.sample(items, min(5, len(items)))
                for item in picks:
                    if item.id not in rated_ids:
                        # slight star variation so not all ratings are the same
                        star_val = max(1, min(5, stars + random.randint(-1, 0)))
                        sess.add(Rating(user_id=user.id, item_id=item.id, value=star_val))
                        rated_ids.add(item.id)

            sess.commit()
            print(f"  ✓  {uname} — {len(persona['tags'])} tags, {len(rated_ids)} ratings")
            created += 1

    print(f"\nDone — {created} created, {skipped} skipped.")


if __name__ == "__main__":
    print("Seeding demo users…\n")
    seed_demo_users()
