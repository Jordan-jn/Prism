"""
Demo data seeder — creates 40 realistic user personas across 8 archetypes.
Follows Project Brief section 13 (seed 42, is_demo=True, 15-25 ratings each).

Run:
    python -m src.demo_data
"""
from __future__ import annotations

import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.auth import hash_password
from src.db import get_session, init_db, load_items
from src.models import Item, Profile, Rating, Tag, User, UserTag
from src.profile_service import search_items

random.seed(42)

ARCHETYPES = [
    {
        "id": "scifi",
        "name": "Sci-Fi Enthusiast",
        "tags": ["sci-fi", "action", "adventure", "story-rich", "electronic"],
        "descriptions": [
            "Massive fan of hard sci-fi, cyberpunk aesthetics, and space operas.",
            "Love futuristic exploration games, thoughtful dystopian movies, and synthwave.",
            "Always searching for deep sci-fi world-building, alien encounters, and electronic beats.",
            "Passionate about cyberpunk narratives, artificial intelligence dilemmas, and space simulations.",
            "Fascinated by space travel, techno-thrillers, and ambient electronic soundscapes."
        ],
        "rates": [("game", "sci-fi", 5), ("movie", "sci-fi", 5), ("music", "electronic", 5), ("game", "action", 4)],
    },
    {
        "id": "horror",
        "name": "Dark & Horror Aficionado",
        "tags": ["horror", "dark", "atmospheric", "mystery", "intense"],
        "descriptions": [
            "Love terrifying horror games, psychological thrillers, and dark atmospheric soundtracks.",
            "Drawn to haunted mysteries, cosmic dread, and slow-burn psychological horror films.",
            "The darker and more intense the atmosphere, the better. Heavy themes and suspense.",
            "Big fan of survival horror, occult thrillers, and eerie, brooding instrumentals.",
            "Enjoy psychological terror, creepy atmospheres, and dark ambient sound design."
        ],
        "rates": [("game", "horror", 5), ("movie", "horror", 5), ("game", "dark", 4), ("music", "dark", 4)],
    },
    {
        "id": "fantasy",
        "name": "Epic Fantasy Adventurer",
        "tags": ["fantasy", "rpg", "adventure", "epic", "classical"],
        "descriptions": [
            "Passionate about rich RPGs, sweeping high-fantasy epics, and grand orchestral music.",
            "Love dragons, medieval lore, heroic quests, and legendary cinematic soundtracks.",
            "Immersive fantasy worlds with deep magic systems, open exploration, and classical scores.",
            "Sword and sorcery enthusiast who loves role-playing games and epic fantasy sagas.",
            "Hooked on mythical kingdoms, orchestral battle themes, and high-adventure storytelling."
        ],
        "rates": [("game", "rpg", 5), ("movie", "fantasy", 5), ("music", "classical", 5), ("game", "adventure", 4)],
    },
    {
        "id": "cozy",
        "name": "Cozy & Relaxing",
        "tags": ["cozy", "relaxing", "uplifting", "acoustic", "family"],
        "descriptions": [
            "All about calm, gentle gaming, feel-good family movies, and warm acoustic songs.",
            "Enjoy relaxing farming sims, heartwarming animated films, and acoustic folk music.",
            "Looking for cozy vibes, peaceful exploration, and wholesome storytelling to unwind.",
            "Love low-stress creative games, uplifting comedies, and acoustic guitar melodies.",
            "Peaceful, soothing content: cozy life sims, gentle animation, and relaxing instrumentals."
        ],
        "rates": [("game", "cozy", 5), ("movie", "family", 4), ("music", "acoustic", 5), ("game", "relaxing", 4)],
    },
    {
        "id": "action",
        "name": "High-Octane Action",
        "tags": ["action", "shooter", "energetic", "heavy", "intense"],
        "descriptions": [
            "Pure adrenaline: fast-paced competitive shooters, blockbuster action films, and heavy rock.",
            "Love intense firefights, high-stakes combat movies, and aggressive energetic music.",
            "Hardcore gamer into tactical shooters, martial arts spectacles, and driving heavy metal.",
            "Fast action all the way. Thrilling explosions, frantic gameplay, and high-tempo beats.",
            "All about speed, reflexes, superhero action blockbusters, and intense rhythm."
        ],
        "rates": [("game", "shooter", 5), ("movie", "action", 5), ("music", "heavy", 5), ("game", "action", 4)],
    },
    {
        "id": "melancholy",
        "name": "Melancholic & Emotional",
        "tags": ["melancholic", "emotional", "drama", "acoustic", "nostalgic"],
        "descriptions": [
            "Drawn to deep emotional drama, bittersweet indie games, and melancholic acoustic songs.",
            "Love tear-jerking movies, introspective stories, and hauntingly beautiful music.",
            "Appreciate tragic narratives, atmospheric indie titles, and nostalgic acoustic melodies.",
            "Look for heart-wrenching storytelling, emotionally heavy character arcs, and poetic songs.",
            "Passionate about artistic drama, poignant narratives, and melancholic indie sounds."
        ],
        "rates": [("movie", "drama", 5), ("game", "emotional", 5), ("music", "acoustic", 5), ("movie", "melancholic", 4)],
    },
    {
        "id": "mystery",
        "name": "Mystery & Detective",
        "tags": ["mystery", "crime", "thriller", "puzzle", "dark"],
        "descriptions": [
            "Detective mysteries, complex murder investigations, puzzle games, and neo-noir cinema.",
            "Love cracking hard riddles, crime thrillers with huge twists, and tense atmospheric music.",
            "Big fan of investigative mystery games, forensic thrillers, and cerebral puzzle challenges.",
            "Fascinated by unsolved cold cases, dark crime dramas, and clever detective narratives.",
            "Puzzle-solving enthusiast who loves espionage thrillers and dark, moody noir scores."
        ],
        "rates": [("game", "puzzle", 5), ("movie", "mystery", 5), ("movie", "crime", 4), ("game", "mystery", 4)],
    },
    {
        "id": "speed",
        "name": "Speed & Competitive Sports",
        "tags": ["sports", "racing", "energetic", "pop", "hip-hop"],
        "descriptions": [
            "Speed demons, track racing simulations, competitive sports tournaments, and hype pop music.",
            "Love realistic racing games, inspiring sports biopics, and high-energy workout playlists.",
            "Competitive sports gaming, motorsport culture, fast racing cars, and upbeat hip-hop.",
            "Driven by leaderboard competition, tournament championships, and driving energetic beats.",
            "Enthusiast of Formula 1 racing, athletic achievements, and modern energetic pop."
        ],
        "rates": [("game", "racing", 5), ("game", "sports", 5), ("music", "pop", 5), ("music", "hip-hop", 4)],
    },
]

DEMO_PASSWORD = "password123"


def generate_personas() -> list[dict]:
    personas = []
    idx = 1
    for arch in ARCHETYPES:
        for i in range(5):
            uname = f"{arch['id']}_user_{i+1}"
            desc = arch["descriptions"][i]
            personas.append({
                "username": uname,
                "archetype": arch["id"],
                "description": desc,
                "tags": arch["tags"],
                "rates": arch["rates"],
            })
            idx += 1
    return personas


def seed_demo_users() -> None:
    """Populate 40 demo personas with 15-25 ratings each across all 3 domains."""
    init_db()
    load_items()

    personas = generate_personas()
    created = 0
    skipped = 0

    with get_session() as sess:
        # Pre-fetch items per domain for random noise sampling
        all_items = sess.query(Item).all()
        random_items_pool = list(all_items)

        for p in personas:
            uname = p["username"]
            existing = sess.query(User).filter(User.username == uname).first()
            if existing:
                skipped += 1
                continue

            user = User(
                username=uname,
                password_hash=hash_password(DEMO_PASSWORD),
                is_public=True,
                is_demo=True,
            )
            sess.add(user)
            sess.flush()

            profile = Profile(user_id=user.id, description=p["description"])
            sess.add(profile)

            # Assign archetype tags to user_tags
            for tag_name in p["tags"]:
                tag = sess.query(Tag).filter(Tag.name == tag_name).first()
                if tag:
                    sess.add(UserTag(user_id=user.id, tag_id=tag.id, weight=1.0, source="demo"))

            # Assign 15-22 archetype-correlated ratings
            rated_ids: set[int] = set()
            for domain, tag_name, target_stars in p["rates"]:
                candidates = search_items(sess, domain=domain, tag=tag_name, limit=25)
                sample_size = min(len(candidates), random.randint(4, 6))
                for it in random.sample(candidates, sample_size):
                    if it.id not in rated_ids:
                        star_val = max(1, min(5, target_stars + random.choice([0, 0, -1])))
                        sess.add(Rating(user_id=user.id, item_id=it.id, value=star_val))
                        rated_ids.add(it.id)

            # Add 3-5 random "noise" ratings (around 20% noise, ratings 1-4)
            noise_sample = random.sample(random_items_pool, 4)
            for it in noise_sample:
                if it.id not in rated_ids:
                    noise_stars = random.choice([1, 2, 3, 4])
                    sess.add(Rating(user_id=user.id, item_id=it.id, value=noise_stars))
                    rated_ids.add(it.id)

            sess.commit()
            created += 1

    print(f"Seeding complete: {created} personas created, {skipped} already existed (total: {len(personas)}).")


if __name__ == "__main__":
    print("Generating 40 demo personas across 8 archetypes…")
    seed_demo_users()
