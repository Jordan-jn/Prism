"""Tests for data prep on synthetic datasets."""
import pandas as pd
from pathlib import Path
from src.data_prep import build_items, COLUMNS


def test_build_items_synthetic(tmp_path):
    raw_dir = tmp_path / "raw"
    raw_dir.mkdir()
    out_dir = tmp_path / "out"

    # 1. Synthetic Steam games
    steam_df = pd.DataFrame([{
        "appid": 10,
        "name": "Synthetic Game",
        "release_date": "2020-01-01",
        "english": 1,
        "developer": "Studio A",
        "genres": "Action;Adventure",
        "steamspy_tags": "Open World;Sci-fi;Story Rich",
        "positive_ratings": 100,
        "negative_ratings": 10,
    }])
    steam_df.to_csv(raw_dir / "steam.csv", index=False)

    # 2. Synthetic Spotify tracks
    spotify_df = pd.DataFrame([{
        "track_id": "track_1",
        "track_name": "Synthetic Track",
        "artists": "Artist X",
        "track_genre": "synth-pop",
        "popularity": 75,
        "valence": 0.8,
        "energy": 0.85,
        "danceability": 0.7,
        "acousticness": 0.1,
        "instrumentalness": 0.2,
        "speechiness": 0.05,
        "loudness": -5.0,
    }])
    spotify_df.to_csv(raw_dir / "dataset.csv", index=False)

    # Run build
    items = build_items(raw_dir, out_dir, n_per_domain=10)
    assert len(items) == 2
    for col in COLUMNS:
        assert col in items.columns

    # Verify tags and signal
    for tags in items["tags"]:
        assert len(tags.split()) >= 2
