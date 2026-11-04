"""Skrip komputasi dan analisis statistik distribusi chunking korpus ClaimWise AI.

Mengevaluasi tiga konfigurasi chunking baku (A: 100/15, B: 200/30, C: 300/50),
menghitung metrik kualitas (panjang kata, batas kalimat, overlap aktual),
serta mempublikasikan file hasil benchmarks/results/chunk_stats.csv dan
visualisasi histogram benchmarks/results/chunk_length_hist.png.
"""

import json
import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from src.rag.chunking import (
    CONFIG_A,
    CONFIG_B,
    CONFIG_C,
    Chunk,
    ChunkConfig,
    STANDARD_CONFIGS,
    chunk_document,
    count_words,
    split_into_sentences,
)


def calculate_actual_overlap_words(chunk_a: Chunk, chunk_b: Chunk) -> int:
    """Menghitung jumlah kata tumpang tindih aktual antara chunk_a dan chunk_b berurutan."""
    sents_a = split_into_sentences(chunk_a.text)
    sents_b = split_into_sentences(chunk_b.text)

    overlap_words = 0
    # Periksa kalimat dari akhir chunk_a yang muncul di awal chunk_b
    for i in range(1, min(len(sents_a), len(sents_b)) + 1):
        tail_a = sents_a[-i:]
        head_b = sents_b[:i]
        if tail_a == head_b:
            overlap_words = sum(count_words(s) for s in tail_a)

    return overlap_words


def is_sentence_boundary_compliant(text: str) -> bool:
    """Memeriksa apakah teks berakhir pada tanda baca akhir kalimat yang sah."""
    stripped = text.strip()
    if not stripped:
        return True
    last_char = stripped[-1]
    if last_char in [".", "!", "?", '"', "'", "”", "’"]:
        return True
    return False


def evaluate_config_on_corpus(
    config: ChunkConfig,
    manifest_path: str = "data/corpus/processed/corpus_manifest.json",
) -> Tuple[Dict[str, Any], List[int]]:
    """Menjalankan chunking untuk satu konfigurasi di seluruh korpus dan mengumpulkan metrik."""
    with open(manifest_path, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    all_chunks: List[Chunk] = []
    chunk_lengths: List[int] = []
    overlaps: List[int] = []
    sentence_boundary_hits = 0

    for doc_info in manifest["documents"]:
        proc_file = doc_info["processed_file"]
        with open(proc_file, "r", encoding="utf-8") as pf:
            text = pf.read()

        base_meta = {
            "source_file": doc_info["source_file"],
            "title": doc_info["title"],
            "doc_type": doc_info["doc_type"],
            "doc_code": doc_info.get("doc_code", "-"),
            "page": doc_info.get("page_count", 1),
        }

        chunks = chunk_document(doc_info["doc_id"], text, config, base_meta)
        all_chunks.extend(chunks)

        for i, c in enumerate(chunks):
            w_len = count_words(c.text)
            chunk_lengths.append(w_len)
            if is_sentence_boundary_compliant(c.text):
                sentence_boundary_hits += 1

            if i > 0:
                ol = calculate_actual_overlap_words(chunks[i - 1], c)
                overlaps.append(ol)

    total_chunks = len(all_chunks)
    avg_words = float(np.mean(chunk_lengths)) if chunk_lengths else 0.0
    min_words = int(np.min(chunk_lengths)) if chunk_lengths else 0
    max_words = int(np.max(chunk_lengths)) if chunk_lengths else 0
    boundary_pct = (sentence_boundary_hits / total_chunks * 100.0) if total_chunks else 100.0
    avg_overlap = float(np.mean(overlaps)) if overlaps else 0.0

    stats = {
        "config_name": config.name,
        "target_chunk_size": config.chunk_size_words,
        "target_overlap": config.overlap_words,
        "total_chunks": total_chunks,
        "avg_words": round(avg_words, 2),
        "min_words": min_words,
        "max_words": max_words,
        "sentence_boundary_pct": round(boundary_pct, 2),
        "avg_actual_overlap": round(avg_overlap, 2),
    }

    return stats, chunk_lengths


def run_benchmark_and_generate_artifacts(
    results_dir: str = "benchmarks/results",
) -> pd.DataFrame:
    """Menjalankan evaluasi untuk ketiga konfigurasi dan menyimpan csv & plot histogram."""
    res_path = Path(results_dir)
    res_path.mkdir(parents=True, exist_ok=True)

    records: List[Dict[str, Any]] = []
    lengths_map: Dict[str, List[int]] = {}

    for config in STANDARD_CONFIGS:
        stat, lengths = evaluate_config_on_corpus(config)
        records.append(stat)
        lengths_map[config.name] = lengths

    df = pd.DataFrame(records)
    csv_path = res_path / "chunk_stats.csv"
    df.to_csv(csv_path, index=False)
    print(f"Statistik chunking berhasil disimpan di: {csv_path}")

    # Buat visualisasi histogram beresolusi 300 DPI
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5), sharey=True)
    colors = ["#2B6CB0", "#319795", "#D69E2E"]

    for idx, config in enumerate(STANDARD_CONFIGS):
        ax = axes[idx]
        lengths = lengths_map[config.name]
        mean_val = df.loc[df["config_name"] == config.name, "avg_words"].values[0]

        ax.hist(lengths, bins=15, color=colors[idx], edgecolor="black", alpha=0.8, rwidth=0.85)
        ax.axvline(config.chunk_size_words, color="red", linestyle="--", linewidth=1.5, label=f"Target ({config.chunk_size_words})")
        ax.axvline(mean_val, color="navy", linestyle="-", linewidth=1.5, label=f"Rata-rata ({mean_val:.1f})")

        ax.set_title(f"Konfigurasi {config.name} (Ukuran: {config.chunk_size_words}, Overlap: {config.overlap_words})", fontsize=10, fontweight="bold")
        ax.set_xlabel("Jumlah Kata per Chunk", fontsize=9)
        if idx == 0:
            ax.set_ylabel("Frekuensi", fontsize=9)
        ax.grid(axis="y", linestyle=":", alpha=0.6)
        ax.legend(fontsize=8, loc="upper right")

    plt.suptitle("Distribusi Panjang Chunk Korpus Inhealth Berdasarkan Konfigurasi", fontsize=12, fontweight="bold", y=1.02)
    plt.tight_layout()

    plot_path = res_path / "chunk_length_hist.png"
    plt.savefig(plot_path, dpi=300, bbox_inches="tight")
    plt.close()
    print(f"Histogram distribusi berhasil disimpan di: {plot_path}")

    return df


if __name__ == "__main__":
    df_results = run_benchmark_and_generate_artifacts()
    print("\n" + "=" * 80)
    print("                     TABEL CHUNK_STATS.CSV")
    print("=" * 80)
    print(df_results.to_string(index=False))
    print("=" * 80 + "\n")
