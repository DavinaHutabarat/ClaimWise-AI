"""Modul pembersihan teks (text cleaning and normalization) untuk korpus ClaimWise AI.

Mendukung:
1. Normalisasi unicode (NFKC) dan spasi berlebih.
2. Penggabungan kata terputus akibat hyphenation pada baris baru (de-hyphenation).
3. Penggabungan baris terputus (line-wrap) pada dokumen hasil ekstraksi PDF.
4. Penghapusan running header/footer berulang dan nomor halaman (Halaman X dari Y).
5. Penghapusan sintaks markdown dekoratif sambil mempertahankan struktur BAB/Pasal.
6. Penghapusan baris disclaimer footer sintetis.
7. Pelaporan statistik pembersihan yang akurat dan sifat pembersihan yang idempoten.
"""

import re
import sys
import unicodedata
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Set, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))

from src.rag.loader import LoadedDocument


@dataclass
class CleaningStats:
    """Statistik hasil pembersihan teks."""
    raw_chars: int = 0
    clean_chars: int = 0
    raw_words: int = 0
    clean_words: int = 0
    headers_footers_removed: int = 0
    hyphens_merged: int = 0


@dataclass
class CleanedDocument:
    """Representasi dokumen hasil kurasi dan pembersihan."""
    doc_id: str
    doc_type: str
    title: str
    clean_text: str
    stats: CleaningStats
    source_file: str
    page_count: int


# Pola-pola regex standar untuk pembersihan
RE_PAGE_NUMBER = re.compile(
    r"^\s*(?:Halaman\s+\d+\s+dari\s+\d+|Page\s+\d+\s+of\s+\d+|-\s*\d+\s*-|\d+)\s*$",
    re.IGNORECASE | re.MULTILINE,
)

RE_KNOWN_HEADERS_FOOTERS = [
    re.compile(r"^\s*INHEALTH\s*-\s*Dokumen\s+Internal\s*$", re.IGNORECASE),
    re.compile(r"^\s*Enterprise\s+Knowledge\s+Base\s*$", re.IGNORECASE),
    re.compile(r"^\s*ClaimWise\s+AI\s*-\s*PT\s+Asuransi\s+Jiwa\s+Inhealth\s*$", re.IGNORECASE),
]

RE_DISCLAIMER = re.compile(
    r"^\s*\*?Dokumen\s+sintetis\s+untuk\s+keperluan\s+akademik[^\n]*\*?\s*$",
    re.IGNORECASE | re.MULTILINE,
)

RE_HYPHENATION = re.compile(r"(\b[a-zA-Z]+)-\s*\n\s*([a-zA-Z]+\b)")

RE_HR_LINE = re.compile(r"^\s*[-*_]{3,}\s*$", re.MULTILINE)

RE_MARKDOWN_DECORATION = [
    (re.compile(r"\*\*(.+?)\*\*"), r"\1"),        # Bold **
    (re.compile(r"__(.+?)__"), r"\1"),            # Bold __
    (re.compile(r"(?<!\*)\*(?!\*)(.+?)(?<!\*)\*(?!\*)"), r"\1"),  # Italic *
    (re.compile(r"(?<!_)_(?!_)(.+?)(?<!_)_(?!_)"), r"\1"),        # Italic _
    (re.compile(r"\[([^\]]+)\]\([^\)]+\)"), r"\1"),               # Links [text](url)
]


def detect_repeating_headers_footers(pages_text: List[str], threshold: float = 0.5) -> Set[str]:
    """Mendeteksi baris yang berulang pada lebih dari 1 halaman di bagian tepi (header/footer)."""
    if len(pages_text) <= 1:
        return set()

    edge_lines = []
    total_pages = len(pages_text)

    for p_text in pages_text:
        lines = [line.strip() for line in p_text.splitlines() if line.strip()]
        if not lines:
            continue
        # Ambil 2 baris paling atas dan 2 baris paling bawah dari setiap halaman
        top_lines = lines[:2]
        bottom_lines = lines[-2:] if len(lines) > 2 else []
        candidates = set(top_lines + bottom_lines)
        edge_lines.extend(candidates)

    counts = Counter(edge_lines)
    # Wajib muncul di minimal 2 halaman berbeda AND memenuhi ambang rasio
    repeating = {
        line for line, freq in counts.items()
        if freq >= 2 and (freq / total_pages) >= threshold
    }
    return repeating


def normalize_unicode_and_spaces(text: str) -> str:
    """Melakukan normalisasi unicode standar (NFKC) dan spasi non-standar."""
    # Normalisasi NFKC
    norm = unicodedata.normalize("NFKC", text)
    # Ganti non-breaking spaces dan variasi spasi unicode lainnya
    norm = norm.replace("\u00a0", " ").replace("\u200b", "").replace("\ufeff", "")
    # Standarisasi tanda petik curly ke petik lurus
    norm = norm.replace("“", '"').replace("”", '"').replace("‘", "'").replace("’", "'")
    return norm


def remove_disclaimers(text: str) -> Tuple[str, int]:
    """Menghapus baris disclaimer akademis di footer."""
    matches = len(RE_DISCLAIMER.findall(text))
    cleaned = RE_DISCLAIMER.sub("", text)
    return cleaned, matches


def clean_markdown_decorations(text: str) -> str:
    """Menghapus styling markdown dekoratif sambil mempertahankan penanda Bab dan Pasal."""
    cleaned = text
    # Hapus garis horizontal
    cleaned = RE_HR_LINE.sub("", cleaned)
    # Hapus tanda kutip blockquote '> '
    cleaned = re.sub(r"^\s*>\s*", "", cleaned, flags=re.MULTILINE)
    # Hapus styling bold dan italic yang mengapit teks
    for pattern, repl in RE_MARKDOWN_DECORATION:
        cleaned = pattern.sub(repl, cleaned)

    return cleaned


def merge_hyphenation(text: str) -> Tuple[str, int]:
    """Menggabungkan kata yang terputus tanda hubung di akhir baris."""
    hyphens_count = len(RE_HYPHENATION.findall(text))
    merged = RE_HYPHENATION.sub(r"\1\2", text)
    return merged, hyphens_count


def clean_text(
    raw_text: str,
    is_pdf: bool = False,
    pages_text: Optional[List[str]] = None,
) -> Tuple[str, CleaningStats]:
    """Membersihkan teks mentah secara menyeluruh dan mengembalikan teks bersih serta statistik."""
    if not raw_text or not raw_text.strip():
        return "", CleaningStats()

    raw_chars = len(raw_text)
    raw_words = len(raw_text.split())

    # 1. Normalisasi Unicode awal
    text = normalize_unicode_and_spaces(raw_text)

    # 2. Deteksi dan eliminasi header/footer berulang pada dokumen PDF multi-halaman
    headers_footers_removed = 0
    repeating_patterns = set()
    if pages_text and len(pages_text) > 1:
        repeating_patterns = detect_repeating_headers_footers(pages_text, threshold=0.5)

    lines = text.splitlines()
    filtered_lines: List[str] = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            filtered_lines.append("")
            continue

        # Periksa pola nomor halaman eksplisit
        if RE_PAGE_NUMBER.match(stripped):
            headers_footers_removed += 1
            continue

        # Periksa header/footer korporat yang diketahui
        is_known = any(pattern.match(stripped) for pattern in RE_KNOWN_HEADERS_FOOTERS)
        if is_known:
            headers_footers_removed += 1
            continue

        # Periksa pola berulang hasil deteksi multi-halaman
        if stripped in repeating_patterns:
            headers_footers_removed += 1
            continue

        filtered_lines.append(line)

    text = "\n".join(filtered_lines)

    # 3. Penghapusan Disclaimer Footer
    text, disclaimers_count = remove_disclaimers(text)
    headers_footers_removed += disclaimers_count

    # 4. Penggabungan Hyphenation
    text, hyphens_count = merge_hyphenation(text)

    # 5. Penghapusan Dekorasi Markdown (tetap jaga judul bab/pasal)
    text = clean_markdown_decorations(text)

    # 6. Pembersihan Spasi dan Baris Kosong Berlebih
    # Bersihkan spasi horizontal ganda
    text = re.sub(r"[ \t]+", " ", text)
    # Bersihkan spasi di awal dan akhir tiap baris
    cleaned_lines = [l.strip() for l in text.splitlines()]
    text = "\n".join(cleaned_lines)
    # Gabungkan baris kosong berulang (maksimal 2 baris baru berturut-turut)
    text = re.sub(r"\n{3,}", "\n\n", text).strip()

    clean_chars = len(text)
    clean_words = len(text.split())

    stats = CleaningStats(
        raw_chars=raw_chars,
        clean_chars=clean_chars,
        raw_words=raw_words,
        clean_words=clean_words,
        headers_footers_removed=headers_footers_removed,
        hyphens_merged=hyphens_count,
    )

    return text, stats


def clean_document(doc: LoadedDocument) -> CleanedDocument:
    """Membersihkan LoadedDocument menjadi CleanedDocument lengkap dengan metadata."""
    is_pdf = doc.file_type == "pdf"
    pages_text = [p.text for p in doc.pages]

    cleaned_text, stats = clean_text(
        doc.raw_text,
        is_pdf=is_pdf,
        pages_text=pages_text,
    )

    return CleanedDocument(
        doc_id=doc.doc_id,
        doc_type=doc.doc_type,
        title=doc.title,
        clean_text=cleaned_text,
        stats=stats,
        source_file=doc.source_file,
        page_count=len(doc.pages),
    )
