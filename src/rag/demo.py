"""CLI Interaktif Temu Balik Semantik (Semantic Search Demo) ClaimWise AI.

Contoh Penggunaan:
    python -m src.rag.demo "Berapa batas SLA penyelesaian klaim?" --k 3
    python -m src.rag.demo "Resep rendang padang" --k 3
    python -m src.rag.demo "Prosedur intake dokumen" --doc-type SOP
    python -m src.rag.demo (Mode Interaktif)
"""

import argparse
import sys
from pathlib import Path
from typing import Optional

# Pastikan root proyek ada di sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.rag.config import (
    CHROMA_DB_DIR,
    DEFAULT_CHUNK_CONFIG,
    DEFAULT_COLLECTION_NAME,
    DEFAULT_MODEL,
    DEFAULT_THRESHOLD,
    SUPPORTED_CONFIGS,
    SUPPORTED_MODELS,
    get_collection_name,
)
from src.rag.embedder import Embedder
from src.rag.retriever import Retriever
from src.rag.vector_store import VectorStore


def execute_search(
    retriever: Retriever,
    query: str,
    k: int = 3,
    threshold: Optional[float] = DEFAULT_THRESHOLD,
    doc_type: Optional[str] = None,
):
    """Mengeksekusi penelusuran semantik dan menampilkan hasil terformat ke konsol."""
    print("\n" + "-" * 75)
    print(f" Pertanyaan: \"{query}\"")
    if doc_type:
        print(f" Filter Metadata: doc_type = '{doc_type}'")
    print(f" Model Koleksi : {retriever.collection_name}")
    print(f" Threshold     : {threshold if threshold is not None else 'Nonaktif'}")
    print("-" * 75)

    where_filter = {"doc_type": doc_type} if doc_type else None

    results, rejected = retriever.search(
        query=query,
        k=k,
        min_similarity=threshold,
        where=where_filter,
    )

    if rejected:
        print("\n [PENOLAKAN OUT-OF-DOMAIN]")
        print("  Status          : Kueri ditolak (Di Luar Domain Bisnis Inhealth)")
        print(f"  Penyebab        : Skor kemiripan kosinus berada di bawah batas minimum ({threshold:.4f}).")
        print("  Rekomendasi     : Sistem menjaga keselamatan respon LLM dari halusinasi topik non-asuransi.")
        print("-" * 75 + "\n")
        return

    if not results:
        print("\n  Tidak ditemukan dokumen yang cocok dengan filter yang ditentukan.")
        print("-" * 75 + "\n")
        return

    print(f"\n Ditemukan {len(results)} dokumen relevan (Top-{k}):\n")
    for rank, hit in enumerate(results, start=1):
        meta = hit["metadata"]
        doc_title = meta.get("doc_title", meta.get("doc_id", "Dokumen"))
        sec_title = meta.get("section_title", "Umum")
        dtype = meta.get("doc_type", "-")
        doc_code = meta.get("doc_code", "-")
        sim = hit["similarity"]
        raw_snippet = hit["text"].replace("\n", " ")
        snippet = raw_snippet[:200] + ("..." if len(raw_snippet) > 200 else "")

        print(f"  [{rank}] Skor Kemiripan: {sim:.4f} ({sim * 100:.1f}%) | Tipe: {dtype} | Kode: {doc_code}")
        print(f"      Judul Dokumen : {doc_title}")
        print(f"      Bab / Bagian  : {sec_title}")
        print(f"      ID Potongan   : {hit['id']}")
        print(f"      Cuplikan Teks : \"{snippet}\"\n")

    print("-" * 75 + "\n")


def main():
    parser = argparse.ArgumentParser(
        description="Demo Temu Balik Semantik Korpus Asuransi Kesehatan Inhealth (ClaimWise AI)"
    )
    parser.add_argument(
        "query",
        nargs="?",
        type=str,
        default=None,
        help="Kueri teks penelusuran (kosongkan untuk mode interaktif)",
    )
    parser.add_argument(
        "--k",
        type=int,
        default=3,
        help="Jumlah dokumen relevan yang ditampilkan (default: 3)",
    )
    parser.add_argument(
        "--doc-type",
        type=str,
        default=None,
        choices=["SOP", "Kebijakan", "Pedoman", "Panduan", "FAQ"],
        help="Filter metadata jenis dokumen (hybrid search)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=DEFAULT_MODEL,
        choices=list(SUPPORTED_MODELS.keys()),
        help=f"Model embedding (default: {DEFAULT_MODEL})",
    )
    parser.add_argument(
        "--config",
        type=str,
        default=DEFAULT_CHUNK_CONFIG,
        choices=list(SUPPORTED_CONFIGS.keys()),
        help=f"Konfigurasi chunking (default: {DEFAULT_CHUNK_CONFIG})",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=DEFAULT_THRESHOLD,
        help=f"Batas ambang kemiripan penolakan kueri (default: {DEFAULT_THRESHOLD})",
    )
    parser.add_argument(
        "--no-threshold",
        action="store_true",
        help="Nonaktifkan filter penolakan threshold",
    )

    args = parser.parse_args()

    active_threshold = None if args.no_threshold else args.threshold
    collection_name = get_collection_name(args.model, args.config)

    print("\n" + "=" * 75)
    print("      CLAIMWISE AI — DEMO VECTOR SEMANTIC SEARCH CHROMADB")
    print("=" * 75)
    print(f" Membuka basis data vektor persisten di: {CHROMA_DB_DIR}")
    vstore = VectorStore(persist_directory=CHROMA_DB_DIR)

    existing_collections = vstore.list_collections()
    if collection_name not in existing_collections:
        print(f" [PERINGATAN] Koleksi '{collection_name}' belum dibangun!")
        print(f" Silakan jalankan ingest terlebih dahulu: python -m src.rag.ingest --model {args.model} --config {args.config}")
        sys.exit(1)

    print(f" Memuat model embedding '{args.model}'...")
    embedder = Embedder(args.model)
    retriever = Retriever(vector_store=vstore, embedder=embedder, collection_name=collection_name)

    if args.query:
        execute_search(
            retriever=retriever,
            query=args.query,
            k=args.k,
            threshold=active_threshold,
            doc_type=args.doc_type,
        )
    else:
        print("\n Memasuki Mode Interaktif (Ketik 'keluar' atau 'exit' untuk berhenti).\n")
        while True:
            try:
                user_q = input(" Masukkan pertanyaan Anda: ").strip()
                if not user_q:
                    continue
                if user_q.lower() in ["exit", "keluar", "quit", "q"]:
                    print("\n Terima kasih telah menggunakan ClaimWise AI Semantic Search Demo.\n")
                    break
                execute_search(
                    retriever=retriever,
                    query=user_q,
                    k=args.k,
                    threshold=active_threshold,
                    doc_type=args.doc_type,
                )
            except (KeyboardInterrupt, EOFError):
                print("\n\n Keluar dari demo.\n")
                break


if __name__ == "__main__":
    main()
