"""Konfigurasi terpusat untuk sistem RAG ClaimWise AI.

Mendefinisikan direktori data, direktori ChromaDB, spesifikasi model embedding,
konfigurasi chunking baku, parameter batching, serta penamaan koleksi vektor.
"""

from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

from src.rag.chunking import CONFIG_A, CONFIG_B, CONFIG_C, ChunkConfig


@dataclass(frozen=True)
class EmbeddingModelSpec:
    """Spesifikasi model embedding dan prefix instruksi."""
    alias: str
    model_name: str
    query_prefix: str = ""
    passage_prefix: str = ""
    dimension: int = 384
    description: str = ""


# Direktori Penyimpanan
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
DATA_DIR = PROJECT_ROOT / "data"
CORPUS_RAW_DIR = DATA_DIR / "corpus" / "raw"
CORPUS_PROCESSED_DIR = DATA_DIR / "corpus" / "processed"
CORPUS_MANIFEST_PATH = CORPUS_PROCESSED_DIR / "corpus_manifest.json"
_ROOT_CHROMA_DIR = PROJECT_ROOT / "chroma_db"
_DATA_CHROMA_DIR = DATA_DIR / "chroma_db"
CHROMA_DB_DIR = _ROOT_CHROMA_DIR if (_ROOT_CHROMA_DIR.exists() or not _DATA_CHROMA_DIR.exists()) else _DATA_CHROMA_DIR
BENCHMARKS_RESULTS_DIR = PROJECT_ROOT / "benchmarks" / "results"

# Spesifikasi Model Embedding yang Didukung
MODEL_MINILM = EmbeddingModelSpec(
    alias="minilm",
    model_name="sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2",
    query_prefix="",
    passage_prefix="",
    dimension=384,
    description="Multilingual MiniLM-L12-v2 (kencang, dense semantic)",
)

MODEL_E5 = EmbeddingModelSpec(
    alias="e5",
    model_name="intfloat/multilingual-e5-small",
    query_prefix="query: ",
    passage_prefix="passage: ",
    dimension=384,
    description="Multilingual E5 Small (asymmetric retrieval with prefix)",
)

SUPPORTED_MODELS: Dict[str, EmbeddingModelSpec] = {
    "minilm": MODEL_MINILM,
    "e5": MODEL_E5,
}

SUPPORTED_CONFIGS: Dict[str, ChunkConfig] = {
    "A": CONFIG_A,
    "B": CONFIG_B,
    "C": CONFIG_C,
}

DEFAULT_BATCH_SIZE = 32
DEFAULT_SIMILARITY_METRIC = "cosine"
CHROMA_COLLECTION_METADATA = {"hnsw:space": "cosine"}

def get_collection_name(model_alias: str, config_name: str) -> str:
    """Menghasilkan nama koleksi ChromaDB terstandarisasi.
    
    Contoh: 'claimwise_minilm_B', 'claimwise_e5_A'
    """
    return f"claimwise_{model_alias}_{config_name}"


# Hasil Kalibrasi Empiris Benchmark Tahap 5
DEFAULT_MODEL = "e5"
DEFAULT_CHUNK_CONFIG = "A"
DEFAULT_THRESHOLD = 0.8395
DEFAULT_COLLECTION_NAME = get_collection_name(DEFAULT_MODEL, DEFAULT_CHUNK_CONFIG)
