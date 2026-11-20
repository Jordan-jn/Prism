"""Shared tag vocabulary and mapping rules.

Games, movies and music do not describe themselves with the same words.
This module translates each domain's own genres/tags into ONE shared
vocabulary (48 tags), so a game, a movie and a track can be compared.
"""
from __future__ import annotations

import json

# --------------------------------------------------------------------------
# The shared vocabulary (48 tags)
# --------------------------------------------------------------------------
GENRE_TAGS = [
    "action", "adventure", "strategy", "puzzle", "simulation", "sports",
    "racing", "rpg", "platformer", "shooter", "fighting", "drama",
    "animation", "family", "thriller",
]
THEME_TAGS = [
    "sci-fi", "fantasy", "horror", "war", "crime", "mystery", "historical",
    "romantic", "anime",
]
MOOD_TAGS = [
    "dark", "atmospheric", "relaxing", "cozy", "melancholic", "energetic",
    "emotional", "intense", "epic", "funny", "uplifting", "nostalgic",
    "story-rich", "exploration",
]
MUSIC_TAGS = [
    "acoustic", "electronic", "heavy", "classical", "hip-hop", "pop", "jazz",
    "folk", "rock", "instrumental",
]
VOCAB = GENRE_TAGS + THEME_TAGS + MOOD_TAGS + MUSIC_TAGS
VOCAB_SET = set(VOCAB)

MAX_TAGS_PER_ITEM = 6


def vocabulary_table():
    """Rows (tag, category) used to write data/tags.csv."""
    rows = []
    for category, tags in (("genre", GENRE_TAGS), ("theme", THEME_TAGS),
                           ("mood", MOOD_TAGS), ("music", MUSIC_TAGS)):
        rows.extend((t, category) for t in tags)
    return rows


# --------------------------------------------------------------------------
# Games (Steam): genres + SteamSpy tags -> shared tags
# --------------------------------------------------------------------------
STEAM_MAP = {
    "action": ["action"], "adventure": ["adventure"], "strategy": ["strategy"],
    "simulation": ["simulation"], "rpg": ["rpg"], "sports": ["sports"],
    "racing": ["racing"], "casual": ["cozy"], "puzzle": ["puzzle"],
    "platformer": ["platformer"], "visual novel": ["story-rich"],
    "anime": ["anime"], "horror": ["horror", "dark"],
    "point & click": ["adventure"], "gore": ["dark", "intense"],
    "violent": ["intense"], "fps": ["shooter", "action", "energetic"],
    "shooter": ["shooter"], "shoot 'em up": ["shooter", "energetic"],
    "open world": ["exploration"], "survival": ["intense", "exploration"],
    "space": ["sci-fi"], "arcade": ["energetic", "nostalgic"],
    "rts": ["strategy"], "turn-based": ["strategy"],
    "turn-based strategy": ["strategy"], "tower defense": ["strategy"],
    "card game": ["strategy"], "classic": ["nostalgic"],
    "retro": ["nostalgic"], "pixel graphics": ["nostalgic"],
    "zombies": ["horror", "dark"], "sci-fi": ["sci-fi"],
    "world war ii": ["war", "historical"], "great soundtrack": ["atmospheric"],
    "story rich": ["story-rich"], "atmospheric": ["atmospheric"],
    "fighting": ["fighting", "energetic"], "management": ["simulation"],
    "fantasy": ["fantasy"], "rogue-like": ["exploration", "intense"],
    "roguelike": ["exploration", "intense"],
    "bullet hell": ["shooter", "intense"], "sandbox": ["exploration"],
    "relaxing": ["relaxing"], "cute": ["cozy", "uplifting"], "dark": ["dark"],
    "psychological horror": ["horror", "dark", "intense"],
    "mystery": ["mystery"], "detective": ["mystery", "crime"],
    "noir": ["dark", "crime"], "cyberpunk": ["sci-fi", "dark"],
    "post-apocalyptic": ["dark", "sci-fi"], "exploration": ["exploration"],
    "funny": ["funny"], "comedy": ["funny"], "emotional": ["emotional"],
    "romance": ["romantic"], "dystopian": ["dark", "sci-fi"],
    "medieval": ["historical", "fantasy"], "magic": ["fantasy"],
    "dark fantasy": ["dark", "fantasy"], "lovecraftian": ["horror", "dark"],
    "stealth": ["thriller"], "war": ["war"], "historical": ["historical"],
    "rhythm": ["energetic"], "colorful": ["cozy", "uplifting"],
    "cartoony": ["family", "cozy"], "cartoon": ["family", "cozy"],
    "family friendly": ["family"],
    "metroidvania": ["exploration", "platformer"],
    "souls-like": ["dark", "intense", "rpg"],
    "hack and slash": ["action", "intense"],
    "beat 'em up": ["action", "fighting"],
    "walking simulator": ["exploration", "story-rich", "relaxing"],
    "choose your own adventure": ["story-rich"],
    "interactive fiction": ["story-rich"], "text-based": ["story-rich"],
    "dating sim": ["romantic"], "life sim": ["cozy", "simulation"],
    "city builder": ["strategy", "simulation", "relaxing"],
    "farming sim": ["cozy", "relaxing", "simulation"],
    "building": ["simulation"], "crafting": ["exploration"],
    "jrpg": ["rpg", "anime"], "action rpg": ["action", "rpg"],
    "action-adventure": ["action", "adventure"], "thriller": ["thriller"],
    "psychological": ["dark"], "difficult": ["intense"],
    "challenging": ["intense"], "fast-paced": ["energetic"],
}

# Steam entries that are software, not games, and adult content.
STEAM_EXCLUDE = {
    "utilities", "design & illustration", "animation & modeling", "education",
    "video production", "software training", "audio production",
    "web publishing", "game development", "photo editing", "accounting",
    "documentary", "tutorial", "nudity", "sexual content",
}


def _split(value, sep=";"):
    if value is None or (isinstance(value, float) and value != value):
        return []
    return [p.strip().lower() for p in str(value).split(sep) if p.strip()]


def _finish(tags):
    """Deduplicate (keeping order), keep only vocabulary tags, cap the size."""
    seen, out = set(), []
    for t in tags:
        if t in VOCAB_SET and t not in seen:
            seen.add(t)
            out.append(t)
    return out[:MAX_TAGS_PER_ITEM]


def is_excluded_steam_row(genres, steamspy_tags):
    parts = set(_split(genres)) | set(_split(steamspy_tags))
    return bool(parts & STEAM_EXCLUDE)


def steam_tags(genres, steamspy_tags):
    """Shared tags for a game. SteamSpy tags are more precise, so they come first."""
    tags = []
    for part in _split(steamspy_tags) + _split(genres):
        tags.extend(STEAM_MAP.get(part, []))
    return _finish(tags)


# --------------------------------------------------------------------------
# Movies (TMDB): genres + keywords -> shared tags
# --------------------------------------------------------------------------
MOVIE_GENRE_MAP = {
    "action": ["action"], "adventure": ["adventure"],
    "animation": ["animation", "family"], "comedy": ["funny"],
    "crime": ["crime", "dark"], "drama": ["drama", "emotional"],
    "family": ["family", "cozy"], "fantasy": ["fantasy"],
    "history": ["historical"], "horror": ["horror", "dark", "intense"],
    "mystery": ["mystery"], "romance": ["romantic", "emotional"],
    "science fiction": ["sci-fi"], "thriller": ["thriller", "intense"],
    "war": ["war", "historical", "intense"], "western": ["adventure", "historical"],
}

MOVIE_KEYWORD_MAP = {
    "dystopia": ["dark", "sci-fi"], "future": ["sci-fi"], "space": ["sci-fi"],
    "alien": ["sci-fi"], "based on novel": ["story-rich"],
    "based on true story": ["story-rich"], "murder": ["crime", "dark"],
    "serial killer": ["dark", "thriller"], "love": ["romantic"],
    "friendship": ["uplifting"], "coming of age": ["emotional", "story-rich"],
    "revenge": ["intense", "dark"], "magic": ["fantasy"], "epic": ["epic"],
    "post-apocalyptic": ["dark", "sci-fi"], "zombie": ["horror", "dark"],
    "war": ["war"], "world war ii": ["war", "historical"],
    "superhero": ["action", "epic"], "heist": ["crime", "thriller"],
    "detective": ["mystery", "crime"], "anime": ["anime"],
    "nostalgia": ["nostalgic"], "musical": ["uplifting"],
    "slasher": ["horror", "dark"], "time travel": ["sci-fi", "mystery"],
    "artificial intelligence": ["sci-fi"], "cyberpunk": ["sci-fi", "dark"],
    "dream": ["atmospheric"], "loss of loved one": ["melancholic", "emotional"],
    "grief": ["melancholic", "emotional"], "depression": ["melancholic", "dark"],
}


def _names(json_text):
    """Names from a TMDB JSON column such as [{"id": 28, "name": "Action"}]."""
    if json_text is None or (isinstance(json_text, float) and json_text != json_text):
        return []
    try:
        data = json.loads(json_text)
    except (TypeError, ValueError):
        return []
    return [str(d.get("name", "")).strip().lower() for d in data if isinstance(d, dict)]


def movie_tags(genres_json, keywords_json):
    tags = []
    for g in _names(genres_json):
        tags.extend(MOVIE_GENRE_MAP.get(g, []))
    for k in _names(keywords_json):
        tags.extend(MOVIE_KEYWORD_MAP.get(k, []))
    return _finish(tags)


# --------------------------------------------------------------------------
# Music (Spotify): genre + audio features -> shared tags
# --------------------------------------------------------------------------
MUSIC_GENRE_MAP = {
    "acoustic": ["acoustic", "relaxing"], "afrobeat": ["energetic", "uplifting"],
    "alt-rock": ["rock"], "alternative": ["rock"],
    "ambient": ["atmospheric", "relaxing", "instrumental"], "anime": ["anime"],
    "black-metal": ["heavy", "dark", "intense"], "bluegrass": ["folk", "acoustic"],
    "blues": ["melancholic", "emotional"], "brazil": ["uplifting"],
    "breakbeat": ["electronic", "energetic"], "cantopop": ["pop"],
    "chicago-house": ["electronic", "energetic"], "chill": ["relaxing"],
    "classical": ["classical", "instrumental", "atmospheric"],
    "club": ["electronic", "energetic"], "country": ["folk"],
    "dance": ["electronic", "energetic"], "dancehall": ["energetic", "uplifting"],
    "death-metal": ["heavy", "dark", "intense"],
    "deep-house": ["electronic", "relaxing"], "detroit-techno": ["electronic"],
    "disco": ["energetic", "nostalgic", "uplifting"],
    "disney": ["family", "uplifting"],
    "drum-and-bass": ["electronic", "energetic", "intense"],
    "dub": ["electronic", "relaxing"], "dubstep": ["electronic", "intense"],
    "edm": ["electronic", "energetic"], "electro": ["electronic"],
    "electronic": ["electronic"], "emo": ["rock", "emotional", "melancholic"],
    "folk": ["folk", "acoustic"], "forro": ["uplifting"],
    "funk": ["energetic", "uplifting"], "garage": ["rock"],
    "gospel": ["emotional", "uplifting"], "goth": ["dark", "atmospheric"],
    "grindcore": ["heavy", "intense", "dark"], "groove": ["uplifting"],
    "grunge": ["rock", "dark"], "guitar": ["rock", "acoustic"],
    "happy": ["uplifting"], "hard-rock": ["rock", "heavy", "energetic"],
    "hardcore": ["heavy", "intense"],
    "hardstyle": ["electronic", "intense", "energetic"],
    "heavy-metal": ["heavy", "intense"], "hip-hop": ["hip-hop"],
    "honky-tonk": ["folk"], "house": ["electronic", "energetic"],
    "idm": ["electronic", "atmospheric"], "indie": ["rock"],
    "indie-pop": ["pop"], "industrial": ["heavy", "dark", "electronic"],
    "j-dance": ["energetic"], "j-idol": ["anime", "pop"],
    "j-pop": ["anime", "pop"], "j-rock": ["anime", "rock"],
    "jazz": ["jazz", "relaxing"], "k-pop": ["pop", "energetic"],
    "latin": ["energetic", "uplifting"], "latino": ["energetic", "uplifting"],
    "mandopop": ["pop"], "metal": ["heavy", "intense"],
    "metalcore": ["heavy", "intense"], "minimal-techno": ["electronic"],
    "mpb": ["acoustic", "uplifting"],
    "new-age": ["relaxing", "atmospheric", "instrumental"],
    "opera": ["classical", "epic", "emotional"], "pagode": ["uplifting"],
    "party": ["energetic", "uplifting"],
    "piano": ["instrumental", "classical", "relaxing"], "pop": ["pop"],
    "pop-film": ["pop", "epic"], "power-pop": ["pop", "energetic"],
    "progressive-house": ["electronic", "energetic"],
    "psych-rock": ["rock", "atmospheric"], "punk": ["rock", "energetic"],
    "punk-rock": ["rock", "energetic"], "r-n-b": ["emotional", "romantic"],
    "reggae": ["relaxing", "uplifting"], "reggaeton": ["energetic", "uplifting"],
    "rock": ["rock"], "rock-n-roll": ["rock", "nostalgic"],
    "rockabilly": ["rock", "nostalgic"], "romance": ["romantic"],
    "sad": ["melancholic", "emotional"], "salsa": ["energetic", "uplifting"],
    "samba": ["energetic", "uplifting"], "sertanejo": ["folk"],
    "show-tunes": ["epic", "uplifting"],
    "singer-songwriter": ["acoustic", "folk", "emotional"],
    "ska": ["energetic", "uplifting"], "sleep": ["relaxing"],
    "songwriter": ["acoustic", "folk"], "soul": ["emotional"],
    "study": ["relaxing", "instrumental"],
    "swedish": ["pop"], "synth-pop": ["pop", "electronic", "nostalgic"],
    "tango": ["romantic", "emotional"], "techno": ["electronic", "energetic"],
    "trance": ["electronic", "energetic", "epic"],
    "trip-hop": ["atmospheric", "melancholic", "electronic"],
}

# Genres that are not really music (spoken word, kids content, noise).
MUSIC_EXCLUDE_GENRES = {"comedy", "children", "kids", "sleep"}


def music_audio_tags(valence, energy, danceability, acousticness,
                     instrumentalness, speechiness, loudness):
    """Mood tags deduced from Spotify audio features (all rules are simple thresholds)."""
    tags = []
    if valence < 0.30 and energy < 0.55:
        tags.append("melancholic")
    if valence < 0.25 and energy >= 0.60:
        tags.extend(["dark", "intense"])
    if energy >= 0.80 and danceability >= 0.60:
        tags.append("energetic")
    if energy >= 0.85 and loudness >= -6:
        tags.append("intense")
    if acousticness >= 0.75:
        tags.append("acoustic")
    if instrumentalness >= 0.50:
        tags.append("instrumental")
    if energy <= 0.30:
        tags.append("relaxing")
    if valence >= 0.75 and energy >= 0.50:
        tags.append("uplifting")
    if speechiness >= 0.33:
        tags.append("hip-hop")
    return tags


def music_tags(track_genre, valence, energy, danceability, acousticness,
               instrumentalness, speechiness, loudness):
    tags = list(MUSIC_GENRE_MAP.get(str(track_genre).strip().lower(), []))
    tags.extend(music_audio_tags(valence, energy, danceability, acousticness,
                                 instrumentalness, speechiness, loudness))
    return _finish(tags)


def validate_tags(tags):
    """Keep only allowed tags. Used for anything that comes from outside
    (for example the answer of an LLM), because that text is untrusted."""
    if isinstance(tags, str):
        tags = tags.replace(",", " ").split()
    return _finish([str(t).strip().lower() for t in tags])
