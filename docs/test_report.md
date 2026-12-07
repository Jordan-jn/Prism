# PRISM — Test Report

**Date:** 2026-12-07  
**Project:** PRISM Cross-Domain Recommender System  
**Test runner:** `pytest -q --tb=short` (CI matrix: Python 3.10, 3.11, 3.12 via `.github/workflows/tests.yml`)  
**Total tests:** 43 passed, 0 failed, 1 warning

---

## Summary Table

| Category | File | # Tests | Result | Notes |
| :--- | :--- | :---: | :---: | :--- |
| **Unit — Tags & Mapping** | `tests/test_tags.py` | 5 | PASS | 48-tag vocab, tag validation & cap at 6, Spotify audio rules, Steam exclusions |
| **Unit — Authentication & Security** | `tests/test_auth.py` | 8 | PASS | Argon2id hashing, validation, auth, cascade delete, admin RBAC, HMAC `?s=` tokens, 30s lockout |
| **Unit — Tag Extraction** | `tests/test_tag_extraction.py` | 4 | PASS | Synonym mapping, empty input, length cap, offline fallback when no LLM key is set |
| **Data Integrity** | `tests/test_data_prep.py` | 1 | PASS | Synthetic pipeline output columns, no duplicates, excluded genres dropped |
| **Database Constraints** | `tests/test_db.py` | 2 | PASS | `ON DELETE CASCADE` on user removal, rating `1..5` check constraint |
| **Service Layer** | `tests/test_profile_service.py` | 6 | PASS | Description/tags save, ratings/search, custom items + input caps, onboarding batch 5-star ratings |
| **Integration — TF-IDF Recommender** | `tests/test_recommender.py` | 3 | PASS | Cross-domain matching, domain filter, thumbs-down exclusion |
| **Integration — SVD Collaborative** | `tests/test_collab_recommender.py` | 4 | PASS | Cross-domain ratings without tags, cold-start/zero overlap, thumbs-down exclusion, public profile filter |
| **UI Smoke Tests** | `tests/test_app_smoke.py` | 2 | PASS | Rejects forged `?u=admin` / bad `?s=` on login gate; renders main feed, onboarding, and SVD view |
| **Model — Evaluation Metrics** | `tests/test_evaluation.py` | 8 | PASS | Hand-computed Precision@K, Recall@K, NDCG@K, coverage, diversity, dispersion, Random & Popularity baselines |
| **TOTAL** | — | **43** | **ALL PASS** | — |

---

## Real `pytest` Output

```text
PS C:\gl projet\project\reco-project> pytest -q --tb=short
...........................................                              [100%]
============================== warnings summary ===============================
tests/test_db.py::test_rating_value_constraint
  C:\Users\jordan\Downloads\project\reco-project\tests\test_db.py:70: SAWarning: New instance <Rating at 0x1d02d44db00> with identity key (<class 'src.models.Rating'>, (1, 1), None) conflicts with persistent instance <Rating at 0x1d02d44cbb0>
    session.commit()

-- Docs: https://docs.pytest.org/en/stable/how-to/capture-warnings.html
43 passed, 1 warning in 12.38s
```

---

## Test Overview by Module

- **`test_tags.py` (5):** `test_vocab_size`, `test_validate_tags`, `test_validate_tags_cap`, `test_music_audio_rules`, `test_steam_exclusion`.
- **`test_auth.py` (8):** `test_password_hashing`, `test_username_validation`, `test_password_validation`, `test_registration_and_auth`, `test_delete_account`, `test_admin_user_privileges`, `test_signed_session_tokens` (checks tampered tokens fail), `test_login_rate_limiting` (5 failures trigger 30s lockout).
- **`test_tag_extraction.py` (4):** `test_keyword_extraction_synonyms`, `test_keyword_extraction_empty`, `test_keyword_extraction_max_limit`, `test_fallback_flow_when_no_llm_key`.
- **`test_data_prep.py` (1):** `test_build_items_synthetic`.
- **`test_db.py` (2):** `test_cascade_delete_user`, `test_rating_value_constraint`.
- **`test_profile_service.py` (6):** `test_set_description_and_tags`, `test_ratings_and_search`, `test_add_custom_item`, `test_search_items_no_detached_error`, `test_onboarding_batch_ratings`, `test_custom_item_input_validation` (title/year/domain checks and 50-item per-user cap).
- **`test_recommender.py` (3):** `test_recommender_basic`, `test_recommender_domain_filter`, `test_recommender_thumbs_down_exclusion`.
- **`test_collab_recommender.py` (4):** `test_svd_cross_domain_recommendations_without_tags`, `test_svd_cold_start_and_zero_overlap`, `test_svd_domain_filter_and_thumbs_down_exclusion`, `test_svd_similar_users_respects_privacy` (private profiles excluded).
- **`test_app_smoke.py` (2):** `test_app_login_gate` (blocks `?u=admin` and forged `?s=` tokens), `test_app_authenticated_session` (loads For You, Onboarding, and SVD mode via `streamlit.testing.v1.AppTest` with 60s timeout).
- **`test_evaluation.py` (8):** `test_precision_at_k_exact`, `test_recall_at_k_exact`, `test_ndcg_at_k_exact`, `test_catalog_coverage_exact`, `test_intra_list_diversity`, `test_cross_domain_dispersion`, `test_random_baseline`, `test_popularity_baseline`.

---

## Known Limits

1. **Synthetic evaluation cohort:** Offline benchmark users (49 demo accounts) were generated using the 48-tag vocabulary, so Precision@10 and Recall@10 numbers reflect clean synthetic alignment rather than noisy production traffic.
2. **Streamlit `AppTest` startup time:** UI smoke tests launch the app with a 60s timeout to account for cold starts on CI runners, and must be run from the `reco-project` root so relative data paths resolve.
3. **SQLAlchemy warning in `test_rating_value_constraint`:** Intentionally inserts a conflicting duplicate `Rating` inside an in-memory session to test DB-level constraints, producing 1 harmless `SAWarning`.

---

## CI Status

Workflow: `.github/workflows/tests.yml` (runs `pytest -q --tb=short` on Python `3.10`, `3.11`, `3.12` on `ubuntu-latest`).  
Repository: https://github.com/Jordan-jn/Prism
