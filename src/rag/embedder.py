"""Modul pembungkus embedding Sentence-Transformers untuk ClaimWise AI.

Mendukung:
1. Model Multilingual MiniLM dan Multilingual E5.
2. Penanganan prefix query/passage berbasis konfigurasi model (bukan hardcoded if-else).
3. Normalisasi L2 otomatis untuk pencarian berbasis cosine distance.
4. Deteksi otomatis perangkat keras (CUDA/CPU).
5. Encoding ber-batch dengan bilah progres.
6. Model caching tingkat modul untuk efisiensi komputasi memori.
"""

import logging
import sys
from pathlib import Path
from typing import Dict, List, Optional, Union

import numpy as np
import torch
from sentence_transformers import SentenceTransformer

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from src.rag.config import (
    DEFAULT_BATCH_SIZE,
    MODEL_MINILM,
    SUPPORTED_MODELS,
    EmbeddingModelSpec,
)

logger = logging.getLogger(__name__)

# Cache modul untuk menyimpan instance SentenceTransformer yang telah dimuat
_MODEL_CACHE: Dict[str, SentenceTransformer] = {}


class Embedder:
    """Pembungkus model Sentence-Transformers dengan normalisasi L2 dan manajemen prefix."""

    def __init__(
        self,
        model_spec_or_alias: Union[EmbeddingModelSpec, str] = MODEL_MINILM,
        device: Optional[str] = None,
        batch_size: int = DEFAULT_BATCH_SIZE,
    ):
        if isinstance(model_spec_or_alias, str):
            alias = model_spec_or_alias.lower()
            if alias not in SUPPORTED_MODELS:
                raise ValueError(
                    f"Model alias '{alias}' tidak didukung. Pilihan: {list(SUPPORTED_MODELS.keys())}"
                )
            self.spec = SUPPORTED_MODELS[alias]
        elif isinstance(model_spec_or_alias, EmbeddingModelSpec):
            self.spec = model_spec_or_alias
        else:
            raise TypeError("model_spec_or_alias harus berupa str atau EmbeddingModelSpec")

        self.batch_size = batch_size

        # Deteksi device otomatis
        if device is None:
            self.device = "cuda" if torch.cuda.is_available() else "cpu"
        else:
            self.device = device

        self.model = self._get_or_load_model()

    def _get_or_load_model(self) -> SentenceTransformer:
        """Memuat model dari cache atau menginisialisasi SentenceTransformer baru."""
        cache_key = f"{self.spec.model_name}::{self.device}"
        if cache_key in _MODEL_CACHE:
            logger.debug("Memakai model embedding dari cache: %s", cache_key)
            return _MODEL_CACHE[cache_key]

        logger.info("Memuat model embedding '%s' pada perangkat '%s'...", self.spec.model_name, self.device)
        try:
            # Coba muat lokal terlebih dahulu jika sudah ada di cache lokal
            model = SentenceTransformer(self.spec.model_name, device=self.device, local_files_only=True)
        except Exception:
            # Jika belum ada di lokal, unduh dari Hugging Face Hub
            model = SentenceTransformer(self.spec.model_name, device=self.device)

        _MODEL_CACHE[cache_key] = model
        return model

    @property
    def dimension(self) -> int:
        """Mengembalikan dimensi vektor embedding model."""
        dim = self.model.get_sentence_embedding_dimension()
        return int(dim) if dim is not None else self.spec.dimension

    def embed_passages(
        self,
        texts: List[str],
        batch_size: Optional[int] = None,
        show_progress_bar: bool = True,
    ) -> np.ndarray:
        """Menghasilkan embedding L2-normalized untuk sekumpulan teks dokumen (passages)."""
        if not texts:
            return np.empty((0, self.dimension), dtype=np.float32)

        bs = batch_size if batch_size is not None else self.batch_size
        prefix = self.spec.passage_prefix

        # Terapkan prefix dokumen sesuai spesifikasi model
        if prefix:
            prefixed = [f"{prefix}{t}" for t in texts]
        else:
            prefixed = texts

        embeddings = self.model.encode(
            prefixed,
            batch_size=bs,
            show_progress_bar=show_progress_bar,
            normalize_embeddings=True,
            convert_to_numpy=True,
        )
        return embeddings.astype(np.float32)

    def embed_query(self, query: str) -> np.ndarray:
        """Menghasilkan embedding L2-normalized untuk teks kueri pencarian."""
        if not query or not query.strip():
            return np.zeros(self.dimension, dtype=np.float32)

        prefix = self.spec.query_prefix
        prefixed = f"{prefix}{query.strip()}" if prefix else query.strip()

        embedding = self.model.encode(
            prefixed,
            normalize_embeddings=True,
            convert_to_numpy=True,
            show_progress_bar=False,
        )
        return embedding.astype(np.float32)
