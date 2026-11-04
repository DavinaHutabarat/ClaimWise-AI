"""Modul penyimpanan vektor ChromaDB persisten untuk ClaimWise AI.

Mendukung:
1. Penyimpanan persisten multi-koleksi per kombinasi model embedding dan ChunkConfig.
2. Metrik ruang jarak kosinus HNSW ({"hnsw:space": "cosine"}).
3. Pembuatan koleksi idempoten (upsert) dan rebuild bersih opsional.
4. Temu balik semantik berperingkat dengan skor similarity = 1 - distance.
5. Pemfilteran metadata terstruktur (where clause) untuk penelusuran hybrid.
"""

import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

import chromadb
import numpy as np
from chromadb.config import Settings

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from src.rag.chunking import Chunk
from src.rag.config import (
    CHROMA_COLLECTION_METADATA,
    CHROMA_DB_DIR,
    DEFAULT_BATCH_SIZE,
)
from src.rag.embedder import Embedder

logger = logging.getLogger(__name__)


class VectorStore:
    """Manajer basis data vektor persisten berbasis ChromaDB."""

    def __init__(self, persist_directory: Union[str, Path] = CHROMA_DB_DIR):
        self.persist_directory = Path(persist_directory)
        self.persist_directory.mkdir(parents=True, exist_ok=True)

        self.client = chromadb.PersistentClient(
            path=str(self.persist_directory),
            settings=Settings(anonymized_telemetry=False),
        )

    def list_collections(self) -> List[str]:
        """Mengembalikan daftar nama koleksi yang tersimpan di ChromaDB."""
        return [c.name for c in self.client.list_collections()]

    def get_or_create_collection(self, name: str) -> chromadb.Collection:
        """Mengambil koleksi yang ada atau membuat koleksi baru dengan metrik kosinus."""
        return self.client.get_or_create_collection(
            name=name,
            metadata=CHROMA_COLLECTION_METADATA,
        )

    def delete_collection(self, name: str) -> bool:
        """Menghapus koleksi dari ChromaDB jika ada."""
        try:
            self.client.delete_collection(name=name)
            logger.info("Koleksi '%s' berhasil dihapus.", name)
            return True
        except Exception:
            return False

    def build_collection(
        self,
        collection_name: str,
        chunks: List[Chunk],
        embedder: Embedder,
        rebuild: bool = False,
        batch_size: int = DEFAULT_BATCH_SIZE,
    ) -> chromadb.Collection:
        """Membangun indeks vektor pada koleksi secara idempoten (upsert) atau rebuild bersih."""
        if rebuild:
            self.delete_collection(collection_name)

        collection = self.get_or_create_collection(collection_name)

        if not chunks:
            logger.warning("Daftar chunks kosong, koleksi '%s' tidak diisi.", collection_name)
            return collection

        logger.info(
            "Mengindeks %d chunk ke koleksi '%s' (Model: %s)...",
            len(chunks),
            collection_name,
            embedder.spec.alias,
        )

        texts = [c.text for c in chunks]
        ids = [c.chunk_id for c in chunks]
        metadatas = [c.metadata for c in chunks]

        # Ekstraksi dense vector embeddings
        embeddings = embedder.embed_passages(texts, batch_size=batch_size, show_progress_bar=True)
        embeddings_list = embeddings.tolist()

        # Batching upsert ke ChromaDB untuk efisiensi transaksi I/O
        upsert_batch_size = 200
        total = len(chunks)
        for start_idx in range(0, total, upsert_batch_size):
            end_idx = min(start_idx + upsert_batch_size, total)
            b_ids = ids[start_idx:end_idx]
            b_texts = texts[start_idx:end_idx]
            b_metas = metadatas[start_idx:end_idx]
            b_embeds = embeddings_list[start_idx:end_idx]

            collection.upsert(
                ids=b_ids,
                documents=b_texts,
                metadatas=b_metas,
                embeddings=b_embeds,
            )

        logger.info(
            "Selesai mengindeks. Total elemen pada koleksi '%s': %d",
            collection_name,
            collection.count(),
        )
        return collection

    def query(
        self,
        collection_name: str,
        text: str,
        embedder: Embedder,
        k: int = 5,
        where: Optional[Dict[str, Any]] = None,
    ) -> List[Dict[str, Any]]:
        """Melakukan penelusuran semantik k-NN dengan metrik similarity = 1 - distance."""
        try:
            collection = self.client.get_collection(name=collection_name)
        except Exception as e:
            logger.error("Koleksi '%s' tidak ditemukan: %s", collection_name, e)
            return []

        coll_count = collection.count()
        if coll_count == 0 or not text or not text.strip():
            return []

        actual_k = min(k, coll_count)
        q_vec = embedder.embed_query(text).tolist()

        query_args: Dict[str, Any] = {
            "query_embeddings": [q_vec],
            "n_results": actual_k,
            "include": ["documents", "metadatas", "distances"],
        }
        if where:
            query_args["where"] = where

        res = collection.query(**query_args)

        hits: List[Dict[str, Any]] = []
        if not res or not res["ids"] or not res["ids"][0]:
            return hits

        matched_ids = res["ids"][0]
        matched_docs = res["documents"][0] if res["documents"] else [""] * len(matched_ids)
        matched_metas = res["metadatas"][0] if res["metadatas"] else [{}] * len(matched_ids)
        matched_dists = res["distances"][0] if res["distances"] else [1.0] * len(matched_ids)

        for doc_id, doc_text, meta, dist in zip(matched_ids, matched_docs, matched_metas, matched_dists):
            # Cosine distance di ChromaDB berada di rentang [0, 2].
            # Untuk normalized embeddings, distance = 1 - cos(theta), sehingga cos(theta) = 1 - distance.
            similarity = float(np.clip(1.0 - dist, 0.0, 1.0))
            hits.append({
                "id": doc_id,
                "text": doc_text,
                "metadata": meta,
                "distance": round(float(dist), 6),
                "similarity": round(similarity, 6),
            })

        # Urutkan menurun berdasarkan kemiripan semantik
        hits.sort(key=lambda x: x["similarity"], reverse=True)
        return hits
