"""Build data/items.csv (games + movies + music) from the Kaggle files.

Usage (from the project folder):
    python -m src.data_prep --raw data/raw

Expected files in the raw folder:
    steam.csv                (Steam Store Games, Kaggle: nikdavis)
    tmdb_5000_movies.csv     (TMDB 5000 Movies, Kaggle: tmdb)  + optional tmdb_5000_credits.csv
    dataset.csv              (Spotify Tracks Dataset, Kaggle: maharshipandya)

A domain whose file is missing is skipped with a warning.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import pandas as pd

from .tags import (MOOD_TAGS, MUSIC_EXCLUDE_GENRES, THEME_TAGS,
                   is_excluded_steam_row, movie_tags, music_tags, steam_tags,
                   vocabulary_table)

COLUMNS = ["domain", "title", "creator", "year", "description", "tags",
           "popularity", "source_id"]
MIN_TAGS = 2
# A mood or theme tag is what lets a game be compared with a movie or a track.
SHARED_SIGNAL = set(MOOD_TAGS) | set(THEME_TAGS)


def _has_signal(tags):
    return any(t in SHARED_SIGNAL for t in tags)


def _year(series):
    return pd.to_datetime(series, errors="coerce").dt.year


def _tags_to_text(tags):
    return " ".join(tags)


# --------------------------------------------------------------------------
# Games
# --------------------------------------------------------------------------
def prepare_games(path, n=1000):
    df = pd.read_csv(path)
    df = df[df["english"] == 1].copy()
    keep = [not is_excluded_steam_row(g, t)
            for g, t in zip(df["genres"], df["steamspy_tags"])]
    df = df[keep].copy()
    df["tags"] = [steam_tags(g, t) for g, t in zip(df["genres"], df["steamspy_tags"])]
    df = df[df["tags"].str.len() >= MIN_TAGS].copy()
    df = df[df["tags"].map(_has_signal)].copy()
    df["popularity"] = df["positive_ratings"] + df["negative_ratings"]
    df = df.sort_values("popularity", ascending=False)
    df = df.drop_duplicates("name").head(n)
    out = pd.DataFrame({
        "domain": "game",
        "title": df["name"].astype(str),
        "creator": df["developer"].fillna("").astype(str).str.split(";").str[0],
        "year": _year(df["release_date"]),
        "description": df["steamspy_tags"].fillna("").str.replace(";", ", "),
        "tags": df["tags"].map(_tags_to_text),
        "popularity": df["popularity"],
        "source_id": df["appid"].astype(str),
    })
    return out[COLUMNS]


# --------------------------------------------------------------------------
# Movies
# --------------------------------------------------------------------------
def _directors(credits_path, movie_ids):
    """Director name for each movie id, read from the credits file."""
    credits = pd.read_csv(credits_path)
    credits = credits[credits["movie_id"].isin(movie_ids)]
    result = {}
    for movie_id, crew in zip(credits["movie_id"], credits["crew"]):
        try:
            people = json.loads(crew)
        except (TypeError, ValueError):
            continue
        for person in people:
            if isinstance(person, dict) and person.get("job") == "Director":
                result[movie_id] = person.get("name", "")
                break
    return result


def prepare_movies(path, n=1000, credits_path=None):
    df = pd.read_csv(path)
    df["tags"] = [movie_tags(g, k) for g, k in zip(df["genres"], df["keywords"])]
    df = df[df["tags"].str.len() >= MIN_TAGS].copy()
    df = df[df["tags"].map(_has_signal)].copy()
    df = df.dropna(subset=["title"])
    df = df.sort_values("vote_count", ascending=False)
    df = df.drop_duplicates("title").head(n)
    directors = {}
    if credits_path and Path(credits_path).exists():
        directors = _directors(credits_path, set(df["id"]))
    out = pd.DataFrame({
        "domain": "movie",
        "title": df["title"].astype(str),
        "creator": df["id"].map(directors).fillna(""),
        "year": _year(df["release_date"]),
        "description": df["overview"].fillna("").str.slice(0, 300),
        "tags": df["tags"].map(_tags_to_text),
        "popularity": df["vote_count"],
        "source_id": df["id"].astype(str),
    })
    return out[COLUMNS]


# --------------------------------------------------------------------------
# Music
# --------------------------------------------------------------------------
def prepare_music(path, n=1000, cap_per_genre=15):
    df = pd.read_csv(path)
    df = df.dropna(subset=["track_name", "artists"])
    df = df[~df["track_genre"].isin(MUSIC_EXCLUDE_GENRES)]
    df = df.sort_values("popularity", ascending=False)
    df = df.drop_duplicates("track_id").drop_duplicates(["track_name", "artists"])
    df = df.groupby("track_genre", sort=False).head(cap_per_genre)  # keep variety
    df = df.sort_values("popularity", ascending=False).head(n * 2)
    df["tags"] = [
        music_tags(r.track_genre, r.valence, r.energy, r.danceability,
                   r.acousticness, r.instrumentalness, r.speechiness, r.loudness)
        for r in df.itertuples()
    ]
    df = df[df["tags"].str.len() >= MIN_TAGS].head(n)
    out = pd.DataFrame({
        "domain": "music",
        "title": df["track_name"].astype(str),
        "creator": df["artists"].astype(str).str.replace(";", ", "),
        "year": pd.NA,
        "description": "Genre: " + df["track_genre"].astype(str),
        "tags": df["tags"].map(_tags_to_text),
        "popularity": df["popularity"],
        "source_id": df["track_id"].astype(str),
    })
    return out[COLUMNS]


# --------------------------------------------------------------------------
# Everything together
# --------------------------------------------------------------------------
def build_items(raw_dir, out_dir, n_per_domain=1000):
    raw, out_dir = Path(raw_dir), Path(out_dir)
    parts = []
    jobs = [
        ("games", raw / "steam.csv", lambda p: prepare_games(p, n_per_domain)),
        ("movies", raw / "tmdb_5000_movies.csv",
         lambda p: prepare_movies(p, n_per_domain, raw / "tmdb_5000_credits.csv")),
        ("music", raw / "dataset.csv", lambda p: prepare_music(p, n_per_domain)),
    ]
    for name, path, func in jobs:
        if not path.exists():
            print(f"WARNING: {path.name} not found, skipping {name}.")
            continue
        part = func(path)
        print(f"{name}: {len(part)} items kept")
        parts.append(part)
    if not parts:
        raise SystemExit("No data file found in " + str(raw))
    items = pd.concat(parts, ignore_index=True)
    items.insert(0, "item_id", range(1, len(items) + 1))
    items["year"] = items["year"].astype("Int64")
    out_dir.mkdir(parents=True, exist_ok=True)
    items.to_csv(out_dir / "items.csv", index=False)
    pd.DataFrame(vocabulary_table(), columns=["tag", "category"]).to_csv(
        out_dir / "tags.csv", index=False)
    print(f"Wrote {len(items)} items to {out_dir / 'items.csv'}")
    return items


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw", default="data/raw", help="folder with the Kaggle CSV files")
    parser.add_argument("--out", default="data", help="folder for items.csv and tags.csv")
    parser.add_argument("--n", type=int, default=1000, help="items per domain")
    args = parser.parse_args()
    build_items(args.raw, args.out, args.n)


if __name__ == "__main__":
    main()
