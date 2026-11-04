"""Modul antarmuka temu balik semantik (Semantic Retriever) untuk ClaimWise AI.

Menyediakan:
1. Penelusuran top-k berbasis cosine similarity.
2. Filter metadata (where clause) untuk hybrid search.
3. Mekanisme penolakan kueri di luar domain (out-of-domain rejection)
   berdasarkan ambang batas minimum kemiripan (min_similarity threshold).
"""

import logging
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from src.rag.embedder import Embedder
from src.rag.vector_store import VectorStore

logger = logging.getLogger(__name__)


class Retriever:
    """Mesin temu balik dokumen semantik dengan verifikasi ambang batas relevansi."""

    def __init__(
        self,
        vector_store: VectorStore,
        embedder: Embedder,
        collection_name: str,
    ):
        self.vector_store = vector_store
        self.embedder = embedder
        self.collection_name = collection_name

    def search(
        self,
        query: str,
        k: int = 5,
        min_similarity: Optional[float] = None,
        where: Optional[Dict[str, Any]] = None,
    ) -> Tuple[List[Dict[str, Any]], bool]:
        """Mencari dokumen relevan terhadap kueri.

        Mengembalikan:
            Tuple (results, rejected):
                results: Daftar dokumen hasil temu balik berperingkat kemiripan kosinus.
                rejected: True jika kueri ditolak karena skor relevansi teratas < min_similarity,
                          False jika kueri diterima dan relevan.
        """
        raw_hits = self.vector_store.query(
            collection_name=self.collection_name,
            text=query,
            embedder=self.embedder,
            k=k,
            where=where,
        )

        if not raw_hits:
            # Jika tidak ada hasil dan ada threshold, anggap tertolak
            return [], (min_similarity is not None)

        if min_similarity is not None:
            top_score = raw_hits[0]["similarity"]
            # Evaluasi penolakan kueri out-of-domain
            if top_score < min_similarity:
                logger.info(
                    "Kueri '%s' ditolak: skor teratas %.4f berada di bawah ambang batas %.4f",
                    query,
                    top_score,
                    min_similarity,
                )
                return [], True

            # Saring elemen yang memenuhi ambang batas minimum
            filtered = [hit for hit in raw_hits if hit["similarity"] >= min_similarity]
            return filtered, False

        return raw_hits, False
