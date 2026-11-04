"""Modul kalkulasi metrik evaluasi temu balik semantik dan kalibrasi threshold.

Mendukung:
1. Hit@k (Hit at k: level dokumen target).
2. MRR (Mean Reciprocal Rank).
3. Precision, Recall, dan F1 untuk deteksi/penolakan kueri out-of-domain.
4. Optimasi grid search threshold kemiripan kosinus.
"""

from typing import Dict, List, Tuple


def compute_hit_at_k(retrieved_doc_ids: List[str], target_docs: List[str], k: int) -> int:
    """Menghitung apakah salah satu target_docs muncul di peringkat top-k (1 jika ya, 0 jika tidak)."""
    if not target_docs:
        return 0
    top_k = retrieved_doc_ids[:k]
    return 1 if any(doc_id in target_docs for doc_id in top_k) else 0


def compute_mrr(retrieved_doc_ids: List[str], target_docs: List[str]) -> float:
    """Menghitung Reciprocal Rank (1/rank) kemunculan dokumen target pertama."""
    if not target_docs:
        return 0.0
    for rank, doc_id in enumerate(retrieved_doc_ids, start=1):
        if doc_id in target_docs:
            return round(1.0 / rank, 6)
    return 0.0


def compute_rejection_metrics(
    predicted_ood: List[bool],
    actual_ood: List[bool],
) -> Dict[str, float]:
    """Menghitung Precision, Recall, dan F1 score untuk prediksi penolakan out-of-domain."""
    if len(predicted_ood) != len(actual_ood):
        raise ValueError("Panjang predicted_ood dan actual_ood harus sama")

    tp = sum(1 for p, a in zip(predicted_ood, actual_ood) if p and a)
    fp = sum(1 for p, a in zip(predicted_ood, actual_ood) if p and not a)
    fn = sum(1 for p, a in zip(predicted_ood, actual_ood) if not p and a)
    tn = sum(1 for p, a in zip(predicted_ood, actual_ood) if not p and not a)

    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) > 0 else 0.0

    return {
        "precision": round(float(precision), 4),
        "recall": round(float(recall), 4),
        "f1": round(float(f1), 4),
        "tp": tp,
        "fp": fp,
        "fn": fn,
        "tn": tn,
    }


def find_optimal_threshold(
    similarities: List[float],
    is_ood_flags: List[bool],
    step: float = 0.005,
) -> Tuple[float, float]:
    """Mencari threshold similarity yang memaksimalkan F1 deteksi OOD (prediksi OOD jika sim < threshold).
    
    Jika terdapat rentang threshold yang menghasilkan F1 maksimal yang sama,
    mengambil titik tengah (midpoint) untuk kestabilan batas keputusan.
    """
    if not similarities or not any(is_ood_flags):
        return 0.5, 0.0

    min_val = max(0.0, min(similarities) - 0.05)
    max_val = min(1.0, max(similarities) + 0.05)

    best_f1 = -1.0
    best_thresholds: List[float] = []

    # Grid search threshold
    curr = min_val
    while curr <= max_val:
        preds = [sim < curr for sim in similarities]
        metrics = compute_rejection_metrics(preds, is_ood_flags)
        f1 = metrics["f1"]
        if f1 > best_f1:
            best_f1 = f1
            best_thresholds = [curr]
        elif abs(f1 - best_f1) < 1e-6 and best_f1 > 0:
            best_thresholds.append(curr)
        curr += step

    if not best_thresholds:
        return 0.5, 0.0

    # Ambil midpoint dari rentang threshold optimal untuk margin keamanan terbaik
    midpoint = (min(best_thresholds) + max(best_thresholds)) / 2.0
    return round(float(midpoint), 4), round(float(best_f1), 4)
