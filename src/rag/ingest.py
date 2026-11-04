"""Antarmuka CLI ingestion pipeline embedding dan indeksasi ChromaDB ClaimWise AI.

Contoh Penggunaan:
    python -m src.rag.ingest --model all --config all --rebuild
    python -m src.rag.ingest --model minilm --config B
"""

import argparse
import json
import logging
import sys
import time
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from src.rag.chunking import Chunk, chunk_document
from src.rag.config import (
    CHROMA_DB_DIR,
    CORPUS_MANIFEST_PATH,
    SUPPORTED_CONFIGS,
    SUPPORTED_MODELS,
    get_collection_name,
)
from src.rag.embedder import Embedder
from src.rag.vector_store import VectorStore

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("ingest")


def load_manifest_documents(manifest_path: Path) -> List[Dict[str, Any]]:
    """Membaca daftar dokumen terkurasi dari berkas manifest korpus."""
    if not manifest_path.exists():
        raise FileNotFoundError(
            f"Katalog manifest tidak ditemukan di: {manifest_path}. Jalankan preprocess_corpus terlebih dahulu."
        )
    with open(manifest_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data["documents"]


def run_ingestion(
    models: List[str],
    configs: List[str],
    rebuild: bool = False,
    persist_dir: Path = CHROMA_DB_DIR,
) -> List[Dict[str, Any]]:
    """Menjalankan seluruh alur pemrosesan: manifest -> chunking -> embedding -> ChromaDB."""
    manifest_docs = load_manifest_documents(CORPUS_MANIFEST_PATH)
    logger.info("Memuat %d dokumen dari manifest korpus...", len(manifest_docs))

    # Pra-hitung chunk untuk tiap konfigurasi yang diminta
    chunk_cache: Dict[str, List[Chunk]] = {}
    for cfg_name in configs:
        cfg = SUPPORTED_CONFIGS[cfg_name]
        chunks_for_cfg: List[Chunk] = []
        for doc in manifest_docs:
            proc_file = Path(doc["processed_file"])
            with open(proc_file, "r", encoding="utf-8") as pf:
                text = pf.read()

            base_meta = {
                "source_file": doc["source_file"],
                "title": doc["title"],
                "doc_type": doc["doc_type"],
                "doc_code": doc.get("doc_code", "-"),
                "page": doc.get("page_count", 1),
            }
            chunks = chunk_document(doc["doc_id"], text, cfg, base_meta)
            chunks_for_cfg.extend(chunks)

        chunk_cache[cfg_name] = chunks_for_cfg
        logger.info("Konfigurasi %s menghasilkan %d total chunks.", cfg_name, len(chunks_for_cfg))

    # Inisialisasi VectorStore
    vstore = VectorStore(persist_directory=persist_dir)
    summary_records: List[Dict[str, Any]] = []

    for model_alias in models:
        logger.info("=" * 60)
        logger.info("Memulai pemrosesan model embedding: %s", model_alias.upper())
        logger.info("=" * 60)
        embedder = Embedder(model_alias)

        for cfg_name in configs:
            coll_name = get_collection_name(model_alias, cfg_name)
            chunks = chunk_cache[cfg_name]

            t_start = time.time()
            coll = vstore.build_collection(
                collection_name=coll_name,
                chunks=chunks,
                embedder=embedder,
                rebuild=rebuild,
            )
            elapsed = time.time() - t_start

            record = {
                "collection_name": coll_name,
                "model": model_alias,
                "config": cfg_name,
                "target_words": SUPPORTED_CONFIGS[cfg_name].chunk_size_words,
                "overlap_words": SUPPORTED_CONFIGS[cfg_name].overlap_words,
                "total_chunks": coll.count(),
                "duration_seconds": round(elapsed, 2),
            }
            summary_records.append(record)
            logger.info(
                "Koleksi '%s' selesai: %d chunks dalam %.2f detik.",
                coll_name,
                coll.count(),
                elapsed,
            )

    return summary_records


def print_ingestion_summary(records: List[Dict[str, Any]]):
    """Menampilkan tabel ringkasan hasil ingestion pipeline ke konsol."""
    df = pd.DataFrame(records)
    df_disp = df.rename(columns={
        "collection_name": "Nama Koleksi",
        "model": "Model",
        "config": "Cfg",
        "target_words": "Ukuran Target",
        "overlap_words": "Overlap",
        "total_chunks": "Total Chunks",
        "duration_seconds": "Waktu (dtk)",
    })

    print("\n" + "=" * 85)
    print("                RINGKASAN INGESTION PIPELINE CHROMADB")
    print("=" * 85)
    print(df_disp.to_string(index=False))
    print("=" * 85)
    total_time = sum(r["duration_seconds"] for r in records)
    print(f"Total Koleksi Dibangun : {len(records)}")
    print(f"Total Waktu Komputasi  : {total_time:.2f} detik")
    print(f"Lokasi ChromaDB        : {CHROMA_DB_DIR}")
    print("=" * 85 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="Pipeline Ingestion Embedding dan Vector Store ChromaDB Persisten ClaimWise AI"
    )
    parser.add_argument(
        "--model",
        choices=["minilm", "e5", "all"],
        default="all",
        help="Model embedding yang digunakan (minilm, e5, atau all)",
    )
    parser.add_argument(
        "--config",
        choices=["A", "B", "C", "all"],
        default="all",
        help="Konfigurasi chunking (A, B, C, atau all)",
    )
    parser.add_argument(
        "--rebuild",
        action="store_true",
        help="Hapus koleksi lama dan bangun ulang indeks secara bersih",
    )
    parser.add_argument(
        "--persist-dir",
        type=str,
        default=str(CHROMA_DB_DIR),
        help="Direktori penyimpanan persisten ChromaDB",
    )

    args = parser.parse_args()

    models_to_run = list(SUPPORTED_MODELS.keys()) if args.model == "all" else [args.model]
    configs_to_run = list(SUPPORTED_CONFIGS.keys()) if args.config == "all" else [args.config]

    summary = run_ingestion(
        models=models_to_run,
        configs=configs_to_run,
        rebuild=args.rebuild,
        persist_dir=Path(args.persist_dir),
    )
    print_ingestion_summary(summary)


if __name__ == "__main__":
    main()
