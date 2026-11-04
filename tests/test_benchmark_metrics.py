"""Unit test untuk fungsi metrik temu balik semantik dan kalibrasi threshold (src/rag/metrics.py)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from src.rag.metrics import (
    compute_hit_at_k,
    compute_mrr,
    compute_rejection_metrics,
    find_optimal_threshold,
)


def test_hit_at_k():
    """Menguji perhitungan Hit@k pada variasi peringkat kemunculan dokumen target."""
    retrieved = ["01_sop_intake", "02_sop_validasi", "04_sop_fast_track"]
    target = ["02_sop_validasi"]

    # Target berada di rank 2
    assert compute_hit_at_k(retrieved, target, k=1) == 0
    assert compute_hit_at_k(retrieved, target, k=2) == 1
    assert compute_hit_at_k(retrieved, target, k=3) == 1

    # Target tidak ada
    assert compute_hit_at_k(retrieved, ["99_tidak_ada"], k=3) == 0
    # Target kosong
    assert compute_hit_at_k(retrieved, [], k=3) == 0


def test_mrr():
    """Menguji perhitungan Mean Reciprocal Rank (1/rank)."""
    retrieved = ["doc_x", "doc_y", "doc_z"]

    # Target di rank 1
    assert compute_mrr(retrieved, ["doc_x"]) == 1.0

    # Target di rank 2 -> 1/2 = 0.5
    assert compute_mrr(retrieved, ["doc_y"]) == 0.5

    # Target di rank 3 -> 1/3 = 0.333333
    assert abs(compute_mrr(retrieved, ["doc_z"]) - (1.0 / 3.0)) < 1e-5

    # Target tidak ditemukan
    assert compute_mrr(retrieved, ["doc_missing"]) == 0.0
    assert compute_mrr(retrieved, []) == 0.0


def test_rejection_metrics():
    """Menguji perhitungan precision, recall, dan f1 score dengan kasus manual terverifikasi."""
    # Skenario: 4 sampel
    # 1: pred=True, actual=True (TP)
    # 2: pred=True, actual=False (FP)
    # 3: pred=False, actual=True (FN)
    # 4: pred=False, actual=False (TN)
    predicted = [True, True, False, False]
    actual = [True, False, True, False]

    metrics = compute_rejection_metrics(predicted, actual)
    assert metrics["tp"] == 1
    assert metrics["fp"] == 1
    assert metrics["fn"] == 1
    assert metrics["tn"] == 1
    assert metrics["precision"] == 0.5
    assert metrics["recall"] == 0.5
    assert metrics["f1"] == 0.5


def test_optimal_threshold_search():
    """Menguji pencarian threshold pemisah optimal antara in-domain dan out-of-domain."""
    # Data sintetis terpisah sempurna:
    # OOD memiliki kemiripan rendah: 0.15, 0.25
    # In-domain memiliki kemiripan tinggi: 0.70, 0.85
    sims = [0.15, 0.25, 0.70, 0.85]
    is_ood = [True, True, False, False]

    thresh, f1 = find_optimal_threshold(sims, is_ood, step=0.01)
    # Threshold optimal harus berada di antara 0.25 dan 0.70 sehingga F1 = 1.0
    assert 0.25 < thresh <= 0.70
    assert f1 == 1.0
