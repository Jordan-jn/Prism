"""Tests for keyword-based tag extraction and fallback mechanism."""
from src.tag_extraction import extract_tags_keywords, extract_tags


def test_keyword_extraction_synonyms():
    text = "I love sad and depressing stories with some space robots."
    tags = extract_tags_keywords(text)
    assert "melancholic" in tags
    assert "sci-fi" in tags
    assert "story-rich" in tags


def test_keyword_extraction_empty():
    assert extract_tags_keywords("") == []
    assert extract_tags_keywords("   ") == []


def test_keyword_extraction_max_limit():
    text = "action adventure rpg shooter puzzle platformer strategy fighting horror sci-fi"
    tags = extract_tags_keywords(text)
    assert len(tags) <= 6  # Capped at MAX_TAGS_PER_ITEM


def test_fallback_flow_when_no_llm_key():
    tags, source = extract_tags("I enjoy chill cozy games and relaxing acoustic music")
    assert source == "fallback"
    assert "relaxing" in tags or "cozy" in tags or "acoustic" in tags
