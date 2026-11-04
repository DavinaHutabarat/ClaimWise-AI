"""Modul chunking word-aware dan rekursif dengan overlap untuk ClaimWise AI.

Mendukung:
1. Konfigurasi baku A (100 kata), B (200 kata), C (300 kata).
2. Pemotongan rekursif hierarkis (section -> paragraph -> sentence -> word).
3. Preservasi kalimat utuh (sentence boundary protection) dan overlap berbasis kalimat.
4. Penggabungan chunk residual yang terlalu kecil ke chunk sebelumnya.
5. Ekstraksi metadata section_title terdekat dan chunk_id deterministik.
"""

import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))


@dataclass(frozen=True)
class ChunkConfig:
    """Konfigurasi parameter chunking berbasis kata."""
    name: str
    chunk_size_words: int
    overlap_words: int


# Tiga konfigurasi baku untuk benchmarking Milestone 3
CONFIG_A = ChunkConfig(name="A", chunk_size_words=100, overlap_words=15)
CONFIG_B = ChunkConfig(name="B", chunk_size_words=200, overlap_words=30)
CONFIG_C = ChunkConfig(name="C", chunk_size_words=300, overlap_words=50)

STANDARD_CONFIGS = [CONFIG_A, CONFIG_B, CONFIG_C]


@dataclass
class Chunk:
    """Representasi unit teks hasil chunking beserta metadata lengkap."""
    chunk_id: str
    doc_id: str
    text: str
    metadata: Dict[str, Any] = field(default_factory=dict)


# Regex untuk mendeteksi penanda heading bab, pasal, bagian, atau FAQ
RE_SECTION_HEADER = re.compile(
    r"^(?:#{1,4}\s+|BAB\s+[IVXLCDM]+[:\s]+|Pasal\s+\d+[:\s]+|BAGIAN\s+[IVXLCDM]+[:\s]+|Pertanyaan\s+\d+[:\s]+)(.+)$",
    re.IGNORECASE | re.MULTILINE,
)

RE_SECTION_LINE = re.compile(
    r"^(?:#{1,4}\s+.*|BAB\s+[IVXLCDM]+.*|Pasal\s+\d+.*|BAGIAN\s+[IVXLCDM]+.*|Pertanyaan\s+\d+.*)$",
    re.IGNORECASE,
)


def split_into_sentences(text: str) -> List[str]:
    """Membagi teks menjadi kalimat-kalimat dengan menjaga tanda baca akhir."""
    if not text.strip():
        return []

    # Pola pemisah kalimat bahasa Indonesia (mempertimbangkan singkatan medis umum s.d., dsb., dkk., dll.)
    # Lindungi singkatan umum
    protected = text
    protected = re.sub(r"\bs\.d\.", "s_d_", protected)
    protected = re.sub(r"\bdll\.", "dll_", protected)
    protected = re.sub(r"\bdsk\.", "dsk_", protected)
    protected = re.sub(r"\bNo\.", "No_", protected)
    protected = re.sub(r"\bDr\.", "Dr_", protected)
    protected = re.sub(r"\bSp\.", "Sp_", protected)

    # Pisahkan berdasarkan tanda akhir kalimat yang diikuti spasi atau newline
    raw_sentences = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'‘“\n])|(?<=[.!?])\n+", protected)

    sentences = []
    for s in raw_sentences:
        restored = s.replace("s_d_", "s.d.").replace("dll_", "dll.").replace("dsk_", "dsk.")
        restored = restored.replace("No_", "No.").replace("Dr_", "Dr.").replace("Sp_", "Sp.")
        cleaned = restored.strip()
        if cleaned:
            sentences.append(cleaned)

    return sentences


def count_words(text: str) -> int:
    """Menghitung jumlah kata berdasarkan pemisahan spasi."""
    return len(text.split())


def extract_sections(text: str) -> List[Tuple[str, str]]:
    """Membagi dokumen menjadi pasangan (section_title, section_body)."""
    lines = text.splitlines()
    sections: List[Tuple[str, str]] = []

    current_title = "Pendahuluan"
    current_lines: List[str] = []

    for line in lines:
        stripped = line.strip()
        if not stripped:
            current_lines.append("")
            continue

        if RE_SECTION_LINE.match(stripped):
            # Simpan section sebelumnya jika ada isinya
            body = "\n".join(current_lines).strip()
            if body:
                sections.append((current_title, body))
            current_title = stripped.lstrip("#").strip()
            current_lines = [stripped]
        else:
            current_lines.append(line)

    body = "\n".join(current_lines).strip()
    if body:
        sections.append((current_title, body))

    if not sections:
        sections = [("Dokumen Penuh", text.strip())]

    return sections


def split_large_sentence(sentence: str, max_words: int) -> List[str]:
    """Membagi kalimat yang sangat panjang melebihi max_words berdasarkan batas kata."""
    words = sentence.split()
    if len(words) <= max_words:
        return [sentence]

    sub_sentences = []
    for i in range(0, len(words), max_words):
        sub = " ".join(words[i : i + max_words])
        sub_sentences.append(sub)
    return sub_sentences


def chunk_document(
    doc_id: str,
    text: str,
    config: ChunkConfig,
    base_metadata: Optional[Dict[str, Any]] = None,
) -> List[Chunk]:
    """Memotong dokumen secara word-aware rekursif dengan overlap kalimat utuh."""
    if not text or not text.strip():
        return []

    if base_metadata is None:
        base_metadata = {}

    target_size = config.chunk_size_words
    target_overlap = config.overlap_words
    min_residual_words = max(20, int(target_size * 0.25))

    sections = extract_sections(text)

    # Kumpulkan seluruh atomic elements (kalimat) beserta section_title-nya
    elements: List[Tuple[str, str]] = []  # (sentence, section_title)

    for sec_title, sec_body in sections:
        paragraphs = [p.strip() for p in sec_body.split("\n\n") if p.strip()]
        for para in paragraphs:
            sentences = split_into_sentences(para)
            for s in sentences:
                s_words = count_words(s)
                if s_words > target_size:
                    for sub in split_large_sentence(s, target_size):
                        elements.append((sub, sec_title))
                else:
                    elements.append((s, sec_title))

    if not elements:
        return []

    # Jika seluruh dokumen lebih pendek dari target_size, kembalikan 1 chunk
    total_doc_words = sum(count_words(el[0]) for el in elements)
    if total_doc_words <= target_size:
        chunk_text = " ".join(el[0] for el in elements)
        meta = dict(base_metadata)
        meta.update({
            "source_file": base_metadata.get("source_file", ""),
            "doc_id": doc_id,
            "doc_title": base_metadata.get("title", ""),
            "doc_type": base_metadata.get("doc_type", ""),
            "section_title": elements[0][1],
            "page": base_metadata.get("page", -1),
            "chunk_index": 0,
            "total_chunks": 1,
            "word_count": count_words(chunk_text),
            "language": "id",
            "chunk_config": config.name,
        })
        return [
            Chunk(
                chunk_id=f"{doc_id}::{config.name}::0000",
                doc_id=doc_id,
                text=chunk_text,
                metadata=meta,
            )
        ]

    # Proses perakitan chunk
    raw_chunks: List[Tuple[List[str], str]] = []  # List of (sentences, primary_section_title)
    current_sentences: List[str] = []
    current_word_count = 0
    current_section = elements[0][1]

    idx = 0
    while idx < len(elements):
        sentence, sec_title = elements[idx]
        s_words = count_words(sentence)

        if current_word_count + s_words <= target_size or not current_sentences:
            current_sentences.append(sentence)
            current_word_count += s_words
            # Update section jika masuk bagian baru
            if len(current_sentences) == 1:
                current_section = sec_title
            idx += 1
        else:
            # Chunk sudah penuh, simpan chunk saat ini
            raw_chunks.append((list(current_sentences), current_section))

            # Hitung kalimat untuk overlap dari akhir chunk saat ini
            overlap_sentences: List[str] = []
            overlap_words_acc = 0
            for prev_s in reversed(current_sentences):
                p_words = count_words(prev_s)
                if overlap_words_acc + p_words <= target_overlap or not overlap_sentences:
                    overlap_sentences.insert(0, prev_s)
                    overlap_words_acc += p_words
                else:
                    break

            # Mulai chunk baru dengan kalimat overlap
            current_sentences = list(overlap_sentences)
            current_word_count = sum(count_words(s) for s in current_sentences)
            current_section = sec_title

    if current_sentences:
        raw_chunks.append((list(current_sentences), current_section))

    # Tangani chunk terakhir jika terlalu kecil (residual)
    if len(raw_chunks) > 1:
        last_sents, last_sec = raw_chunks[-1]
        last_words = sum(count_words(s) for s in last_sents)
        if last_words < min_residual_words:
            # Gabungkan kalimat yang belum ada ke chunk sebelumnya
            prev_sents, prev_sec = raw_chunks[-2]
            for s in last_sents:
                if s not in prev_sents:
                    prev_sents.append(s)
            raw_chunks.pop()

    # Bentuk objek Chunk final dengan metadata lengkap
    total_chunks = len(raw_chunks)
    final_chunks: List[Chunk] = []

    for c_idx, (sents, sec_title) in enumerate(raw_chunks):
        c_text = " ".join(sents).strip()
        c_id = f"{doc_id}::{config.name}::{c_idx:04d}"

        meta = dict(base_metadata)
        meta.update({
            "source_file": base_metadata.get("source_file", ""),
            "doc_id": doc_id,
            "doc_title": base_metadata.get("title", ""),
            "doc_type": base_metadata.get("doc_type", ""),
            "section_title": sec_title,
            "page": base_metadata.get("page", -1),
            "chunk_index": c_idx,
            "total_chunks": total_chunks,
            "word_count": count_words(c_text),
            "language": "id",
            "chunk_config": config.name,
        })

        final_chunks.append(
            Chunk(
                chunk_id=c_id,
                doc_id=doc_id,
                text=c_text,
                metadata=meta,
            )
        )

    return final_chunks
