"""Unit test suite untuk modul chunking word-aware dan rekursif (src/rag/chunking.py).

Menguji 8 persyaratan teknis:
1. Tidak ada chunk yang melebihi batas wajar kapasitas kata.
2. Keberadaan dan ketepatan overlap kalimat antar chunk berurutan.
3. Integritas batas akhir kalimat (sentence boundary preservation).
4. Ekstraksi dan pengisian metadata section_title terdekat.
5. Keunikan dan determinisme chunk_id (doc_id::config::index).
6. Dokumen pendek terangkum menjadi tepat 1 chunk utuh.
7. Penanganan dokumen kosong dan whitespace (menghasilkan empty list).
8. Variasi konfigurasi A, B, dan C menghasilkan jumlah chunk yang berbanding terbalik.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from src.rag.chunking import (
    CONFIG_A,
    CONFIG_B,
    CONFIG_C,
    ChunkConfig,
    chunk_document,
    count_words,
    split_into_sentences,
)


@pytest.fixture
def sample_legal_document() -> str:
    """Teks dokumen sampel korporat multi-bab untuk pengujian chunking."""
    return (
        "# STANDAR OPERASIONAL PROSEDUR\n"
        "## VERIFIKASI KLAIM KESEHATAN TERPADU\n\n"
        "Nomor Dokumen: INH-SOP-TEST\n"
        "Tanggal Berlaku: 1 Januari 2026\n\n"
        "### BAB I: TUJUAN DAN RUANG LINGKUP\n\n"
        "#### Pasal 1: Tujuan Prosedur Operasional\n"
        "1. Menjamin kepastian hukum dan tata kelola klaim asuransi kesehatan yang akuntabel.\n"
        "2. Setiap berkas yang diterima wajib diperiksa kelengkapan faktur dan resume medis dokter.\n"
        "3. Petugas pemeriksa wajib mematuhi batas waktu pelayanan yang ditetapkan regulator.\n\n"
        "#### Pasal 2: Ruang Lingkup Verifikator\n"
        "Prosedur ini mengikat seluruh Junior Adjuster dan Senior Adjuster di seluruh kantor cabang Inhealth. "
        "Verifikator dilarang merangkap jabatan sebagai otorisator persetujuan pada berkas yang sama. "
        "Pemisahan fungsi ini bertujuan untuk menjaga independensi dan objektivitas penilaian biaya.\n\n"
        "### BAB II: TINGKATAN TRIASE KLAIM\n\n"
        "#### Pasal 3: Klasifikasi Jalur Cepat dan Standar\n"
        "Klaim dengan nilai di bawah lima juta rupiah diarahkan ke jalur FastTrack untuk persetujuan kilat. "
        "Klaim dengan nilai di atas dua puluh lima juta rupiah membutuhkan persetujuan berjenjang dari Approval Officer. "
        "Apabila ditemukan indikasi klaim ganda, berkas wajib dipindahkan ke status investigasi khusus. "
        "Penyelidikan mendalam akan dilakukan oleh tenaga pemeriksa bersertifikasi kepatuhan anti-fraud. "
        "Laporan investigasi harus diserahkan kepada pimpinan unit dalam waktu paling lambat empat belas hari kerja."
    )


def test_chunk_size_within_reasonable_bounds(sample_legal_document):
    """1. Memastikan tidak ada chunk yang melebihi batas wajar toleransi ukuran target."""
    config = CONFIG_A  # Target 100 kata
    chunks = chunk_document("doc_test", sample_legal_document, config)

    assert len(chunks) > 1
    for chunk in chunks:
        # Toleransi batas wajar (maksimal 1.25x target karena menjaga keutuhan kalimat)
        assert chunk.metadata["word_count"] <= int(config.chunk_size_words * 1.25)
        assert chunk.metadata["word_count"] > 0


def test_overlap_consistency(sample_legal_document):
    """2. Memastikan keberadaan kalimat overlap antar chunk berurutan."""
    config = CONFIG_A  # Target 100 kata, overlap 15 kata
    chunks = chunk_document("doc_test", sample_legal_document, config)

    assert len(chunks) >= 2
    # Periksa tumpang tindih antara chunk pertama dan kedua
    first_chunk_text = chunks[0].text
    second_chunk_text = chunks[1].text

    sents_first = split_into_sentences(first_chunk_text)
    sents_second = split_into_sentences(second_chunk_text)

    # Kalimat terakhir di chunk pertama harus muncul di awal chunk kedua
    last_sent_first = sents_first[-1]
    assert last_sent_first in second_chunk_text
    assert sents_second[0] == last_sent_first


def test_sentence_boundary_integrity(sample_legal_document):
    """3. Memastikan tidak ada kalimat yang terpotong di akhir chunk (berakhir dengan tanda baca sah)."""
    config = CONFIG_A
    chunks = chunk_document("doc_test", sample_legal_document, config)

    for chunk in chunks:
        stripped = chunk.text.strip()
        last_char = stripped[-1]
        assert last_char in [".", "!", "?", '"', "'", "”", "’"], (
            f"Chunk terpotong tanpa tanda baca akhir: {stripped[-30:]}"
        )


def test_section_title_extracted(sample_legal_document):
    """4. Memastikan metadata section_title terisi dengan judul bab/pasal terdekat."""
    config = CONFIG_A
    chunks = chunk_document("doc_test", sample_legal_document, config)

    section_titles = [c.metadata["section_title"] for c in chunks]
    assert all(bool(st and st.strip()) for st in section_titles)
    # Harus ada bagian yang mereferensikan BAB atau Pasal
    combined_titles = " ".join(section_titles)
    assert "BAB" in combined_titles or "Pasal" in combined_titles or "STANDAR" in combined_titles


def test_chunk_id_uniqueness_and_determinism(sample_legal_document):
    """5. Memastikan chunk_id bersifat unik dan deterministik sesuai format f'{doc_id}::{config.name}::{chunk_index:04d}'."""
    config = CONFIG_A
    run1 = chunk_document("doc_alpha", sample_legal_document, config)
    run2 = chunk_document("doc_alpha", sample_legal_document, config)

    # Uji keunikan dalam satu run
    chunk_ids = [c.chunk_id for c in run1]
    assert len(chunk_ids) == len(set(chunk_ids))

    # Uji format pola ID
    for idx, c in enumerate(run1):
        expected_id = f"doc_alpha::A::{idx:04d}"
        assert c.chunk_id == expected_id
        assert c.metadata["chunk_index"] == idx
        assert c.metadata["total_chunks"] == len(run1)

    # Uji determinisme antar run
    for c1, c2 in zip(run1, run2):
        assert c1.chunk_id == c2.chunk_id
        assert c1.text == c2.text


def test_short_document_single_chunk():
    """6. Memastikan dokumen pendek di bawah chunk_size_words menjadi tepat 1 chunk utuh."""
    short_text = "Pasal 1: Ketentuan Umum. Ini adalah dokumen ringkas dengan total kurang dari lima puluh kata."
    config = CONFIG_A  # 100 kata
    chunks = chunk_document("doc_short", short_text, config)

    assert len(chunks) == 1
    assert chunks[0].chunk_id == "doc_short::A::0000"
    assert chunks[0].metadata["total_chunks"] == 1
    assert chunks[0].metadata["chunk_index"] == 0
    assert chunks[0].text == short_text


def test_empty_document():
    """7. Memastikan teks kosong atau whitespace menghasilkan list chunk kosong."""
    config = CONFIG_A
    assert chunk_document("doc_empty", "", config) == []
    assert chunk_document("doc_empty", "    \n\n\t  ", config) == []


def test_different_configs_produce_different_chunk_counts(sample_legal_document):
    """8. Memastikan konfigurasi A (100 kata), B (200 kata), dan C (300 kata) menghasilkan jumlah chunk berbeda."""
    chunks_a = chunk_document("doc_scale", sample_legal_document, CONFIG_A)
    chunks_b = chunk_document("doc_scale", sample_legal_document, CONFIG_B)
    chunks_c = chunk_document("doc_scale", sample_legal_document, CONFIG_C)

    count_a = len(chunks_a)
    count_b = len(chunks_b)
    count_c = len(chunks_c)

    # Jumlah chunk harus berbanding terbalik dengan ukuran target: N_A > N_B >= N_C
    assert count_a > count_b, f"Config A ({count_a}) harus lebih banyak dari Config B ({count_b})"
    assert count_b >= count_c, f"Config B ({count_b}) harus lebih banyak atau sama dengan Config C ({count_c})"
