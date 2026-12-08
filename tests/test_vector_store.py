"""Unit test suite untuk VectorStore dan Retriever ChromaDB (src/rag/vector_store.py).

Menguji 7 aspek penting:
1. Persistensi lintas instance client (pembacaan kembali dari disk tanpa re-indexing).
2. Sifat idempoten dari operasi upsert (tidak menggandakan chunk yang sama).
3. Batasan skor similarity pada rentang [0.0, 1.0] dan urutan ranking menurun.
4. Preservasi lengkap seluruh field metadata chunk.
5. Fungsionalitas pemfilteran metadata (where clause) untuk hybrid search.
6. Mekanisme penolakan kueri out-of-domain pada ambang batas relevansi minimum.
7. Ketahanan terhadap kueri pada koleksi yang kosong.
"""

import sys
from pathlib import Path
from typing import List

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.rag.chunking import Chunk
from src.rag.config import EmbeddingModelSpec
from src.rag.retriever import Retriever
from src.rag.vector_store import VectorStore


class MockEmbedder:
    """Mock embedder deterministik berbasis hash kata untuk eksekusi unit test cepat tanpa PyPI."""

    def __init__(self, dimension: int = 16):
        self.spec = EmbeddingModelSpec(
            alias="mock",
            model_name="mock-model",
            query_prefix="",
            passage_prefix="",
            dimension=dimension,
        )
        self.dimension = dimension

    def _hash_vector(self, text: str) -> np.ndarray:
        vec = np.zeros(self.dimension, dtype=np.float32)
        words = text.lower().split()
        for w in words:
            idx = abs(hash(w)) % self.dimension
            vec[idx] += 1.0
        norm = np.linalg.norm(vec)
        if norm > 0:
            vec /= norm
        return vec

    def embed_passages(self, texts: List[str], **kwargs) -> np.ndarray:
        return np.array([self._hash_vector(t) for t in texts], dtype=np.float32)

    def embed_query(self, query: str) -> np.ndarray:
        return self._hash_vector(query)


@pytest.fixture
def mock_embedder():
    return MockEmbedder(dimension=16)


@pytest.fixture
def sample_chunks():
    """Kumpulan chunk sampel dengan metadata kaya untuk pengujian vektor."""
    return [
        Chunk(
            chunk_id="doc1::A::0000",
            doc_id="01_sop_intake",
            text="Intake dokumen klaim rawat jalan dan verifikasi kuitansi asli.",
            metadata={
                "doc_id": "01_sop_intake",
                "doc_title": "SOP Intake Klaim",
                "doc_type": "SOP",
                "section_title": "BAB I: TUJUAN",
                "page": 1,
                "language": "id",
            },
        ),
        Chunk(
            chunk_id="doc1::A::0001",
            doc_id="01_sop_intake",
            text="Pemeriksaan keabsahan stempel basah rumah sakit dan tanda tangan dokter.",
            metadata={
                "doc_id": "01_sop_intake",
                "doc_title": "SOP Intake Klaim",
                "doc_type": "SOP",
                "section_title": "BAB II: PERSYARATAN",
                "page": 1,
                "language": "id",
            },
        ),
        Chunk(
            chunk_id="doc2::A::0000",
            doc_id="02_kebijakan_sla",
            text="Standar tingkat layanan batas waktu pembayaran klaim maksimal empat belas hari kerja.",
            metadata={
                "doc_id": "02_kebijakan_sla",
                "doc_title": "Kebijakan SLA Klaim",
                "doc_type": "Kebijakan",
                "section_title": "Pasal 3: Durasi Pelayanan",
                "page": 2,
                "language": "id",
            },
        ),
    ]


def test_persistence_across_client_instances(tmp_path, mock_embedder, sample_chunks):
    """1. Memastikan koleksi yang ditulis oleh satu client persisten terbaca oleh client baru."""
    coll_name = "test_persistence_coll"

    # Instance Client 1: Membangun koleksi dan menyimpan ke disk
    vs1 = VectorStore(persist_directory=tmp_path)
    vs1.build_collection(coll_name, sample_chunks, mock_embedder)
    del vs1

    # Instance Client 2: Membuka direktori yang sama dari proses baru
    vs2 = VectorStore(persist_directory=tmp_path)
    coll = vs2.client.get_collection(coll_name)
    assert coll.count() == len(sample_chunks)

    # Pastikan query berjalan sukses pada client kedua
    hits = vs2.query(coll_name, "verifikasi kuitansi klaim", mock_embedder, k=2)
    assert len(hits) == 2
    valid_ids = {c.chunk_id for c in sample_chunks}
    assert all(h["id"] in valid_ids for h in hits)


def test_upsert_idempotency(tmp_path, mock_embedder, sample_chunks):
    """2. Memastikan pemanggilan build_collection berulang tidak menggandakan chunk (idempoten)."""
    coll_name = "test_idempotency_coll"
    vs = VectorStore(persist_directory=tmp_path)

    # Putaran pertama
    vs.build_collection(coll_name, sample_chunks, mock_embedder, rebuild=False)
    coll = vs.client.get_collection(coll_name)
    assert coll.count() == 3

    # Putaran kedua dengan data yang sama persis
    vs.build_collection(coll_name, sample_chunks, mock_embedder, rebuild=False)
    coll_updated = vs.client.get_collection(coll_name)
    assert coll_updated.count() == 3, "Upsert tidak boleh menggandakan data yang ada"


def test_similarity_bounds_and_ranking(tmp_path, mock_embedder, sample_chunks):
    """3. Memastikan skor similarity berada di [0, 1] dan terurut menurun."""
    coll_name = "test_ranking_coll"
    vs = VectorStore(persist_directory=tmp_path)
    vs.build_collection(coll_name, sample_chunks, mock_embedder)

    hits = vs.query(coll_name, "layanan batas waktu pembayaran klaim", mock_embedder, k=3)
    assert len(hits) == 3

    prev_sim = 1.01
    for hit in hits:
        sim = hit["similarity"]
        assert 0.0 <= sim <= 1.0, f"Skor similarity {sim} di luar rentang [0, 1]"
        assert sim <= prev_sim, "Daftar hasil tidak terurut secara menurun"
        prev_sim = sim


def test_metadata_preservation(tmp_path, mock_embedder, sample_chunks):
    """4. Memastikan metadata tersimpan lengkap dan dapat diakses kembali."""
    coll_name = "test_metadata_coll"
    vs = VectorStore(persist_directory=tmp_path)
    vs.build_collection(coll_name, sample_chunks, mock_embedder)

    hits = vs.query(coll_name, "Standar tingkat layanan batas waktu pembayaran klaim maksimal empat belas hari kerja.", mock_embedder, k=1)
    assert len(hits) == 1
    top_meta = hits[0]["metadata"]

    assert top_meta["doc_id"] == "02_kebijakan_sla"
    assert top_meta["doc_type"] == "Kebijakan"
    assert top_meta["section_title"] == "Pasal 3: Durasi Pelayanan"
    assert top_meta["page"] == 2
    assert top_meta["language"] == "id"


def test_where_filtering(tmp_path, mock_embedder, sample_chunks):
    """5. Memastikan pemfilteran metadata (where) menyaring hasil dengan tepat."""
    coll_name = "test_filter_coll"
    vs = VectorStore(persist_directory=tmp_path)
    vs.build_collection(coll_name, sample_chunks, mock_embedder)

    # Filter khusus tipe SOP
    hits_sop = vs.query(coll_name, "klaim", mock_embedder, k=3, where={"doc_type": "SOP"})
    assert len(hits_sop) == 2
    assert all(h["metadata"]["doc_type"] == "SOP" for h in hits_sop)

    # Filter khusus tipe Kebijakan
    hits_pol = vs.query(coll_name, "klaim", mock_embedder, k=3, where={"doc_type": "Kebijakan"})
    assert len(hits_pol) == 1
    assert hits_pol[0]["metadata"]["doc_type"] == "Kebijakan"


def test_out_of_domain_rejection(tmp_path, mock_embedder, sample_chunks):
    """6. Memastikan kueri dengan skor di bawah threshold ditolak dengan flag rejected=True."""
    coll_name = "test_rejection_coll"
    vs = VectorStore(persist_directory=tmp_path)
    vs.build_collection(coll_name, sample_chunks, mock_embedder)

    retriever = Retriever(vector_store=vs, embedder=mock_embedder, collection_name=coll_name)

    # Ambang batas sangat tinggi (pasti tertolak)
    results_rejected, is_rejected = retriever.search(
        query="resep masakan rendang padang",
        k=3,
        min_similarity=0.9999,
    )
    assert is_rejected is True
    assert results_rejected == []

    # Ambang batas rendah (diterima)
    results_accepted, is_rejected_2 = retriever.search(
        query="batas waktu klaim",
        k=3,
        min_similarity=0.01,
    )
    assert is_rejected_2 is False
    assert len(results_accepted) > 0


def test_query_empty_collection(tmp_path, mock_embedder):
    """7. Memastikan penanganan kueri pada koleksi kosong berjalan aman tanpa error."""
    coll_name = "test_empty_coll"
    vs = VectorStore(persist_directory=tmp_path)
    vs.get_or_create_collection(coll_name)

    # Query langsung ke koleksi kosong
    hits = vs.query(coll_name, "tes kueri pada koleksi kosong", mock_embedder, k=5)
    assert hits == []

    # Retriever pada koleksi kosong
    retriever = Retriever(vector_store=vs, embedder=mock_embedder, collection_name=coll_name)
    results, rejected = retriever.search("tes kueri", min_similarity=0.5)
    assert results == []
    assert rejected is True
