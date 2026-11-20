"""Unit tests for the 48 shared tags vocabulary and domain mappings."""
from src.tags import (
    VOCAB,
    validate_tags,
    music_audio_tags,
    is_excluded_steam_row,
)


def test_vocab_size():
    assert len(VOCAB) == 48
    assert len(set(VOCAB)) == 48


def test_validate_tags():
    raw = ["sci-fi", "INVALID_TAG", "dark", "12345", "melancholic"]
    validated = validate_tags(raw)
    assert "sci-fi" in validated
    assert "dark" in validated
    assert "melancholic" in validated
    assert "INVALID_TAG" not in validated


def test_validate_tags_cap():
    lots_of_tags = ["action", "adventure", "strategy", "puzzle", "simulation", "sports", "racing", "rpg"]
    validated = validate_tags(lots_of_tags)
    assert len(validated) <= 6


def test_music_audio_rules():
    # Low valence + low energy -> melancholic and relaxing
    tags = music_audio_tags(valence=0.1, energy=0.2, danceability=0.4, acousticness=0.8,
                            instrumentalness=0.6, speechiness=0.1, loudness=-12)
    assert "melancholic" in tags
    assert "relaxing" in tags
    assert "acoustic" in tags
    assert "instrumental" in tags


def test_steam_exclusion():
    assert is_excluded_steam_row("Animation & Modeling;Utilities", "software") is True
    assert is_excluded_steam_row("Action;Adventure", "Open World;Singleplayer") is False
