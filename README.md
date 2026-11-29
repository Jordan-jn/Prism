# PRISM · Cross-Domain Recommendation System

[![PRISM Tests](https://github.com/Jordan-jn/Prism/actions/workflows/tests.yml/badge.svg)](https://github.com/Jordan-jn/Prism/actions)
[![Python 3.10+](https://img.shields.io/badge/python-3.10+-blue.svg)](https://www.python.org/downloads/)
[![Streamlit 1.67](https://img.shields.io/badge/streamlit-1.67-red.svg)](https://streamlit.io/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

> **Academic Project** · Institut Supérieur d’Informatique d’Ariana (ISI Ariana)  
> Cross-domain recommendation across **Games, Movies, and Music** through a unified 48-tag semantic vocabulary.

---

## Overview

Traditional recommender systems are siloed within a single domain (e.g. Steam recommends only games, Spotify only music, IMDb/Netflix only movies). **PRISM** bridges these media formats by projecting them into a shared 48-tag semantic vocabulary encompassing:
- **Genre tags** (`action`, `adventure`, `rpg`, `strategy`, `puzzle`, `simulation`, `platformer`, `shooter`, etc.)
- **Theme tags** (`sci-fi`, `fantasy`, `horror`, `war`, `crime`, `mystery`, `historical`, `romantic`, `anime`)
- **Mood & Atmosphere tags** (`dark`, `atmospheric`, `relaxing`, `cozy`, `melancholic`, `energetic`, `emotional`, `intense`, `epic`, `nostalgic`, `story-rich`, `exploration`)
- **Music characteristics** (`acoustic`, `electronic`, `heavy`, `classical`, `hip-hop`, `pop`, `jazz`, `folk`, `rock`, `instrumental`)

By mapping each item into this shared space, PRISM computes TF-IDF representations and cosine similarity between user taste profiles and catalog items, enabling cross-domain discovery (e.g., matching a dark, atmospheric sci-fi game with melancholic electronic soundscapes and neo-noir sci-fi films).
...
---

## Key Features

- **Multi-Domain Catalog**: 3,000 curated items (1,000 games from Steam, 1,000 movies from TMDB, 1,000 tracks from Spotify).
- **Hybrid Taste Profile**: Combines explicit user ratings (1–5 stars) with natural language descriptions of atmosphere and narrative vibe.
- **LLM Extraction with Zero-Dependency Fallback**: Extracts semantic tags from taste descriptions using Gemini or rule-based keyword matching when offline.
- **Editorial UI Design**: Built with Streamlit, custom CSS, Fraunces serif headings, Inter Tight body typography, and light/dark theme support.
- **Similar Taste Matching**: Collaborative user discovery computing tag-overlap percentage with public community members.
- **External Integration**: Direct outbound links to Steam, IMDb, and Spotify for each recommended item.
- **Session & Dark Mode Persistence**: Instant state recovery across browser refreshes via lightweight query params.

---

## Architecture & Project Structure

```text
reco-project/
├── .github/workflows/tests.yml   # CI automated test pipeline
├── .streamlit/config.toml        # Streamlit configuration & base design tokens
├── app/
│   ├── main.py                   # Main entrypoint, navigation, and session persistence
│   └── views/
│       ├── login.py              # Authentication gate (sign-in & account creation)
│       ├── recommendations.py    # Editorial "For You" discovery feed
│       ├── profile.py            # User library, rating management, & tag profile
│       ├── settings.py           # Appearance (Dark Mode), privacy, & account settings
│       └── welcome.py            # Initial onboarding screen for new accounts
├── src/
│   ├── auth.py                   # Argon2 salted password hashing & session authentication
│   ├── config.py                 # Environment variables and system constants
│   ├── data_prep.py              # Ingestion & normalization of raw Kaggle datasets
│   ├── db.py                     # SQLAlchemy 2.x SQLite database models and session factory
│   ├── demo_data.py              # Persona generation (40 demo users across 8 archetypes)
│   ├── evaluation.py             # Offline evaluation metrics (Precision@K, NDCG@K, ablation)
│   ├── feedback.py               # Explicit feedback logging (relevant/dismiss)
│   ├── llm.py                    # LLM tag extraction with heuristic fallback
│   ├── models.py                 # Relational schemas (User, Profile, Item, Rating, Feedback)
│   ├── profile_service.py        # Tag extraction and profile management service
│   ├── recommender.py            # TF-IDF vectorizer + Cosine Similarity scoring engine
│   └── tags.py                   # Unified 48-tag vocabulary and domain mapping rules
├── data/
│   ├── items.csv                 # 3,000 normalized multi-domain catalog items
│   ├── tags.csv                  # 48-tag semantic reference
│   └── raw/                      # Raw Kaggle CSVs (ignored by git)
├── styles/
│   ├── theme.css                 # Editorial typography and light mode design system
│   └── dark.css                  # High-contrast dark theme overrides
├── tests/                        # 40 comprehensive pytest test suites (unit, integration, model, UI smoke)
├── docs/                         # Requirements, architecture diagrams, and mockups
└── requirements.txt              # Production and test dependencies
```

---

## Screenshots & Interface Walkthrough

| **Multi-Domain Recommendations ("For You")** | **Taste Profile & Library Management** |
| :---: | :---: |
| ![Recommendations](docs/en/images/EN_07_mockup_recommendations.png) | ![Profile](docs/en/images/EN_06_mockup_profile.png) |

| **Authentication Gate** | **Account Settings & Privacy** |
| :---: | :---: |
| ![Login](docs/en/images/EN_05_mockup_login.png) | ![Settings](docs/en/images/EN_09_mockup_settings.png) |


---

## Getting Started

### 1. Prerequisites
- Python 3.10, 3.11, or 3.12
- Git

### 2. Installation

Clone the repository and install dependencies:
```bash
git clone https://github.com/Jordan-jn/prism.git
cd prism
python -m venv .venv

# On Linux/macOS:
source .venv/bin/activate
# On Windows PowerShell:
.venv\Scripts\Activate.ps1

pip install -r requirements.txt
```

### 3. Initialize Database & Demo Personas

Run the database setup script to populate SQLite (`data/app.db`) from `data/items.csv`:
```bash
python -m src.db
python -m src.demo_data
```

### 4. Run the Streamlit Application

```bash
streamlit run app/main.py
```
Open your browser at `http://localhost:8501`. You can sign in using any demo account (e.g. `alex_scifi`, password `password123`) or register a new user.

### 5. Run the Test Suite

```bash
pytest -q
```
All 34 test cases cover authentication, database constraints, recommendation math, offline evaluation metrics, and UI smoke testing.

### 6. Run Offline Evaluation

```bash
python -m src.evaluation
```
Outputs results to `reports/evaluation_results.csv` and `reports/evaluation_summary.md`.

---

## Dataset Credits & Licenses

- **Steam Store Games**: Collected by Nik Davis via Steam / SteamSpy API (CC0 Public Domain).
- **TMDB 5,000 Movies**: The Movie Database metadata via Kaggle (CC BY-NC 4.0).
- **Spotify Tracks Dataset**: Curated by Maharshi Pandya via Spotify Web API (MIT License).

---

## License

This project is licensed under the MIT License.
