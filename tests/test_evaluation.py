"""Unit tests for offline evaluation metrics and baseline models."""
import math
import numpy as np
import pandas as pd
import pytest
from scipy.sparse import csr_matrix

from src.evaluation import (
    precision_at_k,
    recall_at_k,
    ndcg_at_k,
    catalog_coverage,
    intra_list_diversity,
    cross_domain_dispersion,
    RandomBaseline,
    PopularityBaseline,
)


def test_precision_at_k_exact():
    # Recommended: [10, 20, 30], Relevant: {10, 30} -> Hits = 2, K = 3 -> 2/3
    recommended = [10, 20, 30, 40]
    relevant = {10, 30, 99}
    assert precision_at_k(recommended, relevant, k=3) == pytest.approx(2 / 3, rel=1e-4)

    # Empty cases
    assert precision_at_k([], relevant, k=3) == 0.0
    assert precision_at_k(recommended, set(), k=3) == 0.0
    assert precision_at_k(recommended, relevant, k=0) == 0.0


def test_recall_at_k_exact():
    # Recommended: [10, 20, 30], Relevant: {10, 30, 50} -> Hits = 2, Total Relevant = 3 -> 2/3
    recommended = [10, 20, 30]
    relevant = {10, 30, 50}
    assert recall_at_k(recommended, relevant, k=3) == pytest.approx(2 / 3, rel=1e-4)

    # All relevant found
    assert recall_at_k([10, 30], {10, 30}, k=2) == 1.0

    # No relevant items exist
    assert recall_at_k(recommended, set(), k=3) == 0.0
    assert recall_at_k([], relevant, k=3) == 0.0


def test_ndcg_at_k_exact():
    # Item at rank 1 is relevant -> Ideal ranking -> NDCG = 1.0
    assert ndcg_at_k([10, 20, 30], {10}, k=3) == 1.0

    # Item at rank 2 is relevant -> DCG = 1 / log2(3), IDCG = 1 / log2(2) = 1.0
    expected_ndcg = (1.0 / math.log2(3)) / (1.0 / math.log2(2))
    assert ndcg_at_k([20, 10, 30], {10}, k=3) == pytest.approx(expected_ndcg, rel=1e-4)

    # No items relevant
    assert ndcg_at_k([10, 20, 30], {99}, k=3) == 0.0
    assert ndcg_at_k([], {10}, k=3) == 0.0


def test_catalog_coverage_exact():
    all_recs = {1, 2, 3, 4, 5}
    assert catalog_coverage(all_recs, total_catalog_size=10) == 0.5
    assert catalog_coverage(set(), total_catalog_size=100) == 0.0
    assert catalog_coverage(all_recs, total_catalog_size=0) == 0.0


def test_intra_list_diversity():
    # 2 items with identical vectors (cos_sim = 1.0) -> diversity = 0.0
    matrix_identical = np.array([[1.0, 0.0], [1.0, 0.0]])
    item_map = {1: 0, 2: 1}
    div_identical = intra_list_diversity([1, 2], matrix_identical, item_map)
    assert div_identical == pytest.approx(0.0, abs=1e-5)

    # 2 items completely orthogonal (cos_sim = 0.0) -> diversity = 1.0
    matrix_ortho = np.array([[1.0, 0.0], [0.0, 1.0]])
    div_ortho = intra_list_diversity([1, 2], matrix_ortho, item_map)
    assert div_ortho == pytest.approx(1.0, abs=1e-5)

    # Single item -> diversity = 0.0
    assert intra_list_diversity([1], matrix_ortho, item_map) == 0.0


def test_cross_domain_dispersion():
    recs = [
        {"item_id": 1, "domain": "game"},
        {"item_id": 2, "domain": "movie"},
        {"item_id": 3, "domain": "music"},
    ]
    # Dominant is "game" -> 2 out of 3 outside dominant -> 2/3
    assert cross_domain_dispersion(recs, user_dominant_domain="game") == pytest.approx(2 / 3, rel=1e-4)
    # Dominant is None or empty
    assert cross_domain_dispersion([], user_dominant_domain="game") == 0.0
    assert cross_domain_dispersion(recs, user_dominant_domain=None) == 0.0


def test_random_baseline():
    df = pd.DataFrame({
        "item_id": [1, 2, 3, 4, 5, 6],
        "domain": ["game", "game", "movie", "movie", "music", "music"],
    })
    baseline = RandomBaseline(df, seed=42)
    recs = baseline.recommend(excluded_ids={1, 2}, k=3)
    assert len(recs) == 3
    assert 1 not in recs
    assert 2 not in recs


def test_popularity_baseline():
    df = pd.DataFrame({
        "item_id": [1, 2, 3, 4],
        "domain": ["game", "game", "game", "game"],
        "popularity": [10, 100, 50, 80],
    })
    baseline = PopularityBaseline(df)
    # Ranks should be 2 (100), 4 (80), 3 (50), 1 (10)
    recs = baseline.recommend(excluded_ids={2}, k=2)
    assert recs == [4, 3]
