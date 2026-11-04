"""Skrip pipeline prapemrosesan korpus ClaimWise AI.

Membaca seluruh dokumen mentah pada data/corpus/raw/ (gabungan .md dan .pdf),
menjalankan pipeline pembersihan teks (cleaning and normalization),
menulis berkas teks bersih (.txt) ke data/corpus/processed/,
serta mempublikasikan katalog metadata terpusat corpus_manifest.json.
"""

import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

# Pastikan root direktori proyek ada dalam sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

import pandas as pd

from src.rag.cleaning import clean_document
from src.rag.loader import load_document


def preprocess_corpus(
    raw_dir: str = "data/corpus/raw",
    processed_dir: str = "data/corpus/processed",
) -> List[Dict[str, Any]]:
    """Memproses seluruh korpus dokumen raw dan menyimpannya ke processed."""
    raw_path = Path(raw_dir)
    processed_path = Path(processed_dir)
    processed_path.mkdir(parents=True, exist_ok=True)

    if not raw_path.exists():
        raise FileNotFoundError(f"Direktori raw tidak ditemukan: {raw_path}")

    # Kumpulkan berkas dokumen target:
    # 01 s.d. 09 bertipe .md, 10 s.d. 14 bertipe .pdf
    # Jika ada nama stem yang sama (mis. .md dan .pdf), prioritaskan .pdf untuk 10-14, .md untuk 01-09.
    files_to_process = []
    seen_stems = set()

    # Prioritaskan PDF terlebih dahulu agar dokumen 10-14 diambil dari versi PDF resmi
    pdf_files = sorted(raw_path.glob("*.pdf"))
    for pdf_f in pdf_files:
        files_to_process.append(pdf_f)
        seen_stems.add(pdf_f.stem)

    md_files = sorted(raw_path.glob("*.md"))
    for md_f in md_files:
        if md_f.stem not in seen_stems:
            files_to_process.append(md_f)
            seen_stems.add(md_f.stem)

    files_to_process = sorted(files_to_process, key=lambda p: p.name)

    manifest_docs: List[Dict[str, Any]] = []

    for file_p in files_to_process:
        loaded_doc = load_document(file_p)
        cleaned_doc = clean_document(loaded_doc)

        out_txt_name = f"{cleaned_doc.doc_id}.txt"
        out_txt_path = processed_path / out_txt_name

        with open(out_txt_path, "w", encoding="utf-8") as out_f:
            out_f.write(cleaned_doc.clean_text)

        doc_info: Dict[str, Any] = {
            "doc_id": cleaned_doc.doc_id,
            "doc_code": loaded_doc.metadata.get("doc_code", "-"),
            "title": cleaned_doc.title,
            "doc_type": cleaned_doc.doc_type,
            "file_type": loaded_doc.file_type,
            "source_file": str(file_p),
            "processed_file": str(out_txt_path),
            "page_count": cleaned_doc.page_count,
            "raw_words": cleaned_doc.stats.raw_words,
            "clean_words": cleaned_doc.stats.clean_words,
            "raw_chars": cleaned_doc.stats.raw_chars,
            "clean_chars": cleaned_doc.stats.clean_chars,
            "headers_footers_removed": cleaned_doc.stats.headers_footers_removed,
            "hyphens_merged": cleaned_doc.stats.hyphens_merged,
        }
        manifest_docs.append(doc_info)

    manifest_data = {
        "project": "ClaimWise AI - Milestone 3",
        "description": "Enterprise Corpus Ingestion Manifest",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "total_documents": len(manifest_docs),
        "total_raw_words": sum(d["raw_words"] for d in manifest_docs),
        "total_clean_words": sum(d["clean_words"] for d in manifest_docs),
        "documents": manifest_docs,
    }

    manifest_path = processed_path / "corpus_manifest.json"
    with open(manifest_path, "w", encoding="utf-8") as mf:
        json.dump(manifest_data, mf, indent=2, ensure_ascii=False)

    return manifest_docs


def print_summary_table(manifest_docs: List[Dict[str, Any]]):
    """Menampilkan tabel ringkasan pembersihan korpus menggunakan format DataFrame yang elegan."""
    df = pd.DataFrame(manifest_docs)
    df_display = df[[
        "doc_id",
        "doc_type",
        "file_type",
        "page_count",
        "raw_words",
        "clean_words",
        "headers_footers_removed",
    ]].copy()

    df_display = df_display.rename(columns={
        "doc_id": "ID Dokumen",
        "doc_type": "Tipe",
        "file_type": "Format",
        "page_count": "Hal.",
        "raw_words": "Kata Awal",
        "clean_words": "Kata Bersih",
        "headers_footers_removed": "Header/Footer Dihapus",
    })

    print("\n" + "=" * 90)
    print("                  TABEL RINGKASAN PRAPEMROSESAN KORPUS INHEALTH")
    print("=" * 90)
    print(df_display.to_string(index=False))
    print("=" * 90)
    print(f"Total Dokumen Diproses : {len(manifest_docs)}")
    print(f"Total Kata Mentah      : {sum(d['raw_words'] for d in manifest_docs):,}")
    print(f"Total Kata Bersih      : {sum(d['clean_words'] for d in manifest_docs):,}")
    print(f"Total Header/Footer Cut: {sum(d['headers_footers_removed'] for d in manifest_docs)}")
    print(f"File Manifest Tersimpan: data/corpus/processed/corpus_manifest.json")
    print("=" * 90 + "\n")


if __name__ == "__main__":
    results = preprocess_corpus()
    print_summary_table(results)
