"""Unit test suite untuk modul pembersihan teks (src/rag/cleaning.py).

Menguji 7 aspek penting:
1. De-hyphenation (penggabungan kata terputus baris baru).
2. Penghapusan running header dan footer berulang.
3. Penghapusan variasi nomor halaman (Halaman X dari Y).
4. Pemeliharaan struktur hierarkis Bab dan Pasal.
5. Idempotensi pembersihan teks (f(f(x)) == f(x)).
6. Penanganan dokumen kosong dan whitespace.
7. Penghapusan baris disclaimer sintetis akademik.
"""

import sys
from pathlib import Path

# Pastikan root proyek ada di sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest
from src.rag.cleaning import (
    clean_text,
    merge_hyphenation,
    normalize_unicode_and_spaces,
    remove_disclaimers,
    clean_markdown_decorations,
)


def test_hyphenation():
    """Menguji pemulihan kata yang terputus tanda hubung akibat line break."""
    raw = "Proses pe-\nnyelesaian klaim ganti rugi dilakukan oleh verifi-\nkator senior."
    cleaned, stats = clean_text(raw)
    assert "penyelesaian" in cleaned
    assert "verifikator" in cleaned
    assert "pe-\nnyelesaian" not in cleaned
    assert "verifi-\nkator" not in cleaned
    assert stats.hyphens_merged >= 2


def test_repeating_headers_footers():
    """Menguji eliminasi header dan footer korporat yang berulang di banyak halaman."""
    page_1 = "INHEALTH - Dokumen Internal\nIsi ketentuan bab pertama tentang verifikasi.\nHalaman 1 dari 2"
    page_2 = "INHEALTH - Dokumen Internal\nIsi ketentuan bab kedua tentang pencairan dana.\nHalaman 2 dari 2"

    combined = f"{page_1}\n\n{page_2}"
    cleaned, stats = clean_text(combined, is_pdf=True, pages_text=[page_1, page_2])

    assert "INHEALTH - Dokumen Internal" not in cleaned
    assert "Halaman 1 dari 2" not in cleaned
    assert "Halaman 2 dari 2" not in cleaned
    assert "Isi ketentuan bab pertama" in cleaned
    assert "Isi ketentuan bab kedua" in cleaned
    assert stats.headers_footers_removed >= 4


def test_page_numbers():
    """Menguji penghapusan variasi format nomor halaman."""
    sample = (
        "Ketentuan batas SLA klaim.\n"
        "Halaman 3 dari 10\n"
        "Ketentuan plafon wewenang.\n"
        "Page 4 of 10\n"
        "Ketentuan jam kerja shift.\n"
        "- 5 -\n"
        "Akhir berkas."
    )
    cleaned, stats = clean_text(sample)
    assert "Halaman 3 dari 10" not in cleaned
    assert "Page 4 of 10" not in cleaned
    assert "- 5 -" not in cleaned
    assert "Ketentuan batas SLA klaim." in cleaned
    assert "Ketentuan plafon wewenang." in cleaned
    assert "Ketentuan jam kerja shift." in cleaned
    assert stats.headers_footers_removed >= 3


def test_structure_preservation():
    """Menguji bahwa judul BAB dan penomoran Pasal tetap utuh meskipun markdown dibersihkan."""
    markdown_sample = (
        "# STANDAR OPERASIONAL PROSEDUR\n"
        "## PENILAIAN RISIKO KLAIM\n\n"
        "### BAB I: TUJUAN DAN RUANG LINGKUP\n\n"
        "#### Pasal 1: Tujuan Prosedur\n"
        "1. Petugas **Junior Adjuster** melakukan *verifikasi dokumen* secara **seksama**.\n"
        "2. Rujukan klausul pada [SOP-001](https://inhealth.co.id/sop001).\n\n"
        "#### Pasal 2: Ruang Lingkup\n"
        "Berlaku untuk seluruh verifikator klaim."
    )
    cleaned, _ = clean_text(markdown_sample)

    # Pastikan struktur heading, BAB, dan Pasal tetap ada
    assert "BAB I: TUJUAN DAN RUANG LINGKUP" in cleaned
    assert "Pasal 1: Tujuan Prosedur" in cleaned
    assert "Pasal 2: Ruang Lingkup" in cleaned

    # Pastikan dekorasi markdown (bold **, italic *, link []) telah dibersihkan
    assert "**Junior Adjuster**" not in cleaned
    assert "Junior Adjuster" in cleaned
    assert "*verifikasi dokumen*" not in cleaned
    assert "verifikasi dokumen" in cleaned
    assert "[SOP-001]" not in cleaned
    assert "SOP-001" in cleaned


def test_cleaning_idempotency():
    """Menguji sifat idempotensi: pembersihan berulang tidak mengubah output kedua kali."""
    sample = (
        "# KEBIJAKAN OPERASIONAL\n\n"
        "### BAB II: TINGKATAN SHIFT\n"
        "Petugas verifi-\nkator bekerja pada shift PAGI, SIANG, dan MALAM.\n"
        "Halaman 1 dari 1\n"
        "*Dokumen sintetis untuk keperluan akademik; bukan dokumen resmi perusahaan.*"
    )
    first_pass, _ = clean_text(sample)
    second_pass, _ = clean_text(first_pass)

    assert first_pass == second_pass


def test_empty_document():
    """Menguji ketahanan fungsi pembersihan saat menerima dokumen kosong atau whitespace."""
    empty_str = ""
    cleaned_empty, stats_empty = clean_text(empty_str)
    assert cleaned_empty == ""
    assert stats_empty.raw_chars == 0
    assert stats_empty.clean_chars == 0

    whitespace_str = "    \n\n\t  \r\n   "
    cleaned_ws, stats_ws = clean_text(whitespace_str)
    assert cleaned_ws == ""
    assert stats_ws.clean_chars == 0


def test_disclaimer_removal():
    """Menguji pembersihan footer disclaimer sintetis."""
    sample = (
        "Pasal 10: Ketentuan Penutup\n"
        "Seluruh keputusan wewenang bersifat final.\n\n"
        "*Dokumen sintetis untuk keperluan akademik; bukan dokumen resmi perusahaan.*"
    )
    cleaned, stats = clean_text(sample)
    assert "Dokumen sintetis untuk keperluan akademik" not in cleaned
    assert "Pasal 10: Ketentuan Penutup" in cleaned
    assert stats.headers_footers_removed >= 1
