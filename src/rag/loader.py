"""Modul loader dokumen untuk ClaimWise AI.

Mendukung pembacaan berkas .md, .txt, dan .pdf (menggunakan pypdf) dengan
ekstraksi metadata awal (source_file, doc_type, title, nomor halaman).
"""

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from pypdf import PdfReader


@dataclass
class DocumentPage:
    """Representasi teks per halaman dokumen."""
    page_number: int
    text: str


@dataclass
class LoadedDocument:
    """Representasi dokumen hasil pemuatan awal sebelum pembersihan."""
    doc_id: str
    source_file: str
    file_type: str
    doc_type: str
    title: str
    pages: List[DocumentPage] = field(default_factory=list)
    raw_text: str = ""
    metadata: Dict[str, Any] = field(default_factory=dict)


def detect_doc_type(file_name: str, content: str = "") -> str:
    """Mendeteksi jenis dokumen (SOP, Kebijakan, Pedoman, Panduan, FAQ) dari nama file atau teks."""
    lower_name = file_name.lower()
    if "sop" in lower_name:
        return "SOP"
    if "kebijakan" in lower_name or "pol" in lower_name:
        return "Kebijakan"
    if "pedoman" in lower_name or "gdl" in lower_name:
        return "Pedoman"
    if "panduan" in lower_name:
        return "Panduan"
    if "faq" in lower_name:
        return "FAQ"

    lower_text = content[:300].lower()
    if "standar operasional prosedur" in lower_text:
        return "SOP"
    if "kebijakan" in lower_text:
        return "Kebijakan"
    if "pedoman" in lower_text:
        return "Pedoman"
    if "panduan" in lower_text:
        return "Panduan"
    if "faq" in lower_text or "tanya jawab" in lower_text:
        return "FAQ"

    return "Dokumen Umum"


def extract_title(text: str) -> str:
    """Mengekstrak judul dokumen dari baris awal teks."""
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    if not lines:
        return "Tanpa Judul"

    # Periksa baris markdown judul # atau ##
    h1 = ""
    h2 = ""
    for line in lines[:6]:
        if line.startswith("# ") and not h1:
            h1 = line.lstrip("# ").strip()
        elif line.startswith("## ") and not h2:
            h2 = line.lstrip("# ").strip()

    if h2:
        return h2
    if h1:
        return h1

    return lines[0].replace("#", "").strip()


def extract_doc_code(text: str) -> Optional[str]:
    """Mengekstrak kode dokumen seperti INH-SOP-001 dari teks."""
    match = re.search(r"INH-[A-Z]{3}-\d{3}", text)
    if match:
        return match.group(0)
    return None


def load_document(file_path: Union[str, Path]) -> LoadedDocument:
    """Membaca dokumen (.md, .txt, atau .pdf) dan mengekstrak teks serta metadata awal."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Berkas tidak ditemukan: {path}")

    ext = path.suffix.lower()
    doc_id = path.stem
    source_file = str(path)

    pages: List[DocumentPage] = []
    raw_text = ""

    if ext == ".pdf":
        file_type = "pdf"
        reader = PdfReader(str(path))
        extracted_pages = []
        for idx, page in enumerate(reader.pages, start=1):
            page_text = page.extract_text() or ""
            pages.append(DocumentPage(page_number=idx, text=page_text))
            extracted_pages.append(page_text)
        raw_text = "\n\n".join(extracted_pages)
    elif ext in [".md", ".markdown", ".txt"]:
        file_type = ext.lstrip(".")
        with open(path, "r", encoding="utf-8") as f:
            raw_text = f.read()
        pages.append(DocumentPage(page_number=1, text=raw_text))
    else:
        raise ValueError(f"Ekstensi file tidak didukung: {ext}. Gunakan .pdf, .md, atau .txt")

    doc_type = detect_doc_type(path.name, raw_text)
    title = extract_title(raw_text)
    doc_code = extract_doc_code(raw_text)

    metadata: Dict[str, Any] = {
        "source_file": source_file,
        "file_name": path.name,
        "file_type": file_type,
        "doc_type": doc_type,
        "doc_code": doc_code,
        "page_count": len(pages),
        "total_chars_raw": len(raw_text),
    }

    return LoadedDocument(
        doc_id=doc_id,
        source_file=source_file,
        file_type=file_type,
        doc_type=doc_type,
        title=title,
        pages=pages,
        raw_text=raw_text,
        metadata=metadata,
    )


def load_corpus(dir_path: Union[str, Path], extensions: Optional[List[str]] = None) -> List[LoadedDocument]:
    """Membaca seluruh dokumen dalam direktori sesuai ekstensi yang ditentukan."""
    if extensions is None:
        extensions = [".md", ".txt", ".pdf"]

    dir_p = Path(dir_path)
    if not dir_p.exists():
        raise FileNotFoundError(f"Direktori korpus tidak ditemukan: {dir_p}")

    documents: List[LoadedDocument] = []
    for file_p in sorted(dir_p.iterdir()):
        if file_p.is_file() and file_p.suffix.lower() in extensions:
            doc = load_document(file_p)
            documents.append(doc)

    return documents
