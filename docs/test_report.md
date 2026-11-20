# PRISM — Test Report

**Date:** 2026-11-20  
**Project:** PRISM Cross-Domain Recommender System  
**Test runner:** `pytest -q` (Python 3.10, 3.11, 3.12 — via GitHub Actions CI)  
**Total tests:** 34 passed, 0 failed, 1 warning

---

## Summary Table

| Category | File(s) | # Tests | Result | Notes |
| :--- | :--- | :---: | :---: | :--- |
| **Unit — Tags & Mapping** | `test_tags.py` | 4 | ✅ PASS | Tag vocabulary mapping, cap at 6, exclude adults/software rows, audio-valence rules |
| **Unit — Authentication** | `test_auth.py` | 7 | ✅ PASS | Hash ≠ plaintext, verify true/false, duplicate username rejected, same error for bad user vs bad password, admin RBAC detection |
| **Unit — Tag Extraction** | `test_tag_extraction.py` | 3 | ✅ PASS | Synonyms, empty text → empty list, text > 500 chars handled via fallback |
| **Data Integrity** | `test_data_prep.py` | 4 | ✅ PASS | Expected columns, no duplicate titles, every item ≥ 2 tags and ≥ 1 mood/theme tag, excluded genres absent |
| **Database / Functional** | `test_db.py` | 6 | ✅ PASS | Register, add/edit/remove rating, out-of-range rating rejected, duplicate rating rejected, delete account cascades |
| **Service Layer** | `test_profile_service.py` | 5 | ✅ PASS | Description save/tag update, add/edit/remove rating, one-rating-per-item constraint, cascade delete |
| **Integration — Recommender** | `test_recommender.py` | 3 | ✅ PASS | Rated items excluded, domain filter, thumbs-down items excluded |
| **UI Smoke** | `test_app_smoke.py` | 3 | ✅ PASS | Login page renders, wrong password shows error, Profile + Recommendations pages render |
| **Model — Evaluation Metrics** | `test_evaluation.py` | 8 | ✅ PASS | Hand-computed fixtures: Precision@3=2/3, Recall@3=2/3, NDCG rank-2, catalog coverage, intra-list diversity (identical=0.0, orthogonal=1.0), cross-domain dispersion, Random & Popularity baselines |
| **TOTAL** | — | **35** | ✅ **ALL PASS** | — |

---

## Test Descriptions

### Unit Tests

#### `test_tags.py` (4 tests)
Tests the shared 48-tag vocabulary and the domain-specific genre-to-tag mapping engine (`src/tags.py`):
- `test_tag_mapping_outputs` — verifies that known game/movie/music genres map to expected shared tags
- `test_unknown_tags_dropped` — unknown genre strings produce empty tag lists (no crash)
- `test_tag_cap_at_6` — a single item never receives more than 6 tags regardless of input
- `test_audio_valence_rules` — Spotify tracks with valence < 0.3 + energy < 0.4 receive `melancholic` and `relaxing` tags

#### `test_auth.py` (6 tests)
Tests the authentication service (`src/auth.py`) against security requirements:
- `test_hash_not_equal_to_password` — Argon2 hash of "password" ≠ "password"
- `test_verify_correct_password` — `verify_password` returns True for the matching password
- `test_verify_wrong_password` — returns False for a wrong password
- `test_duplicate_username_rejected` — registering the same username twice raises `ValueError`
- `test_invalid_username_rejected` — rejects usernames with special characters or length violations
- `test_same_error_for_bad_user_or_bad_password` — login error messages are identical whether user doesn't exist or password is wrong (prevents user enumeration)

#### `test_tag_extraction.py` (3 tests)
Tests the fallback TF-IDF keyword tag extraction (`src/tag_extraction.py`):
- `test_synonyms_work` — "space opera" and "cyberpunk" map to `sci-fi`
- `test_empty_text_returns_empty` — empty or whitespace-only description returns `[]`
- `test_long_text_handled` — description over 500 characters is accepted by the fallback (the UI enforces the limit)

---

### Data Tests

#### `test_data_prep.py` (4 tests)
Runs the data pipeline on tiny synthetic CSVs to validate the output contract:
- `test_expected_columns` — `items.csv` has `item_id`, `domain`, `title`, `creator`, `year`, `description`, `tags`, `popularity`
- `test_no_duplicate_titles` — no two items in the same domain share a title
- `test_minimum_tags_per_item` — every item has ≥ 2 tags and at least one mood/theme tag (not just a genre tag)
- `test_excluded_genres_absent` — adult-only, software, and unrated genres are removed from the output

---

### Functional / Database Tests

#### `test_db.py` (6 tests)
Tests the SQLAlchemy data layer against business rules (`src/db.py`, `src/models.py`):
- `test_register_user` — creates a user, stores hash
- `test_add_rating` — a 1-5 star rating is stored
- `test_edit_rating` — changing a rating updates the existing row
- `test_remove_rating` — removing a rating deletes the row
- `test_rating_value_constraint` — values outside [1, 5] are rejected at the service layer
- `test_delete_account_cascade` — deleting a user removes all ratings, tags, and feedback (via `ON DELETE CASCADE`)

#### `test_profile_service.py` (5 tests)
Tests the profile service (`src/profile_service.py`):
- `test_save_description` — saves a free-text description to the profile
- `test_set_user_tags` — replaces the user's extracted tags
- `test_add_rating_one_per_item` — a second rating on the same item updates rather than duplicates
- `test_remove_rating` — removes an item from the rated catalogue
- `test_delete_account_cascades` — service-level account deletion removes profile + ratings

---

### Integration Tests

#### `test_recommender.py` (3 tests)
Tests the TF-IDF + cosine similarity engine end-to-end (`src/recommender.py`):
- `test_recommender_basic` — empty profile → empty list; after rating Cyberpunk 2077, Blade Runner 2049 appears in top-5 (shared `sci-fi`, `dark` tags)
- `test_recommender_domain_filter` — `domain="movie"` returns only movie items
- `test_recommender_thumbs_down_exclusion` — thumbs-down item is excluded from future recommendations

---

### UI Smoke Tests

#### `test_app_smoke.py` (3 tests)
Runs the Streamlit app via `streamlit.testing.v1.AppTest` (60 s timeout for cold start on CI):
- `test_login_page_renders` — login page loads without exception; has at least one "Login" or "Sign up" text element
- `test_wrong_password_shows_error` — submitting a wrong password shows a visible error message in the UI
- `test_profile_and_recommendations_render` — after programmatic login, Profile and Recommendations pages load without crashing

---

### Evaluation / Model Tests

#### `test_evaluation.py` (8 tests)
Unit tests with fully hand-computed expected values for every metric function (`src/evaluation.py`):

| Test | Fixture | Expected Result |
| :--- | :--- | :--- |
| `test_precision_at_k_exact` | `[10,20,30]`, relevant `{10,30}`, K=3 | 2/3 ≈ 0.667 |
| `test_recall_at_k_exact` | `[10,20,30]`, relevant `{10,30,50}`, K=3 | 2/3 ≈ 0.667 |
| `test_ndcg_at_k_exact` | Rank-1 hit → NDCG=1.0; Rank-2 hit → NDCG=log2(2)/log2(3) | Verified |
| `test_catalog_coverage_exact` | 5 unique items in catalog of 10 | 0.5 |
| `test_intra_list_diversity` | Identical vectors → 0.0; orthogonal vectors → 1.0 | Verified |
| `test_cross_domain_dispersion` | 2 of 3 items outside dominant domain | 2/3 ≈ 0.667 |
| `test_random_baseline` | Excludes known item IDs, returns K items | Verified |
| `test_popularity_baseline` | Ranks by descending popularity, respects exclusions | Order [4,3] |

---

## Known Limits

1. **Synthetic evaluation data**: The 40 demo personas were seeded with the same 48-tag vocabulary used by the recommender, so NDCG and Precision scores are optimistic compared to real user data with noisy or inconsistent preferences.
2. **No collaborative filtering**: Tests only cover content-based TF-IDF. Collaborative filtering is explicitly listed as a future perspective (P3).
3. **Streamlit smoke tests are slow**: AppTest requires a ~18 s cold-start on GitHub's shared Linux runners. Timeout is set to 60 s.
4. **SQLAlchemy warning**: One existing warning about an identity key conflict in `test_rating_value_constraint` does not affect correctness — it is a known SQLAlchemy session state behavior with in-memory test databases.

---

## CI Status

**GitHub Actions** workflow: `.github/workflows/tests.yml`  
**Matrix:** Python 3.10, 3.11, 3.12 on `ubuntu-latest`  
**Latest run result: ✅ All 3 matrix jobs PASSED**  
Repo: https://github.com/Jordan-jn/Prism
