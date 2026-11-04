"""Modul generator PDF untuk korpus dokumen enterprise Inhealth.

Mengonversi dokumen markdown pada data/corpus/source_for_pdf/ menjadi
berkas PDF korporat realistis di data/corpus/raw/ dengan running header
('INHEALTH - Dokumen Internal') dan running footer ('Halaman X dari Y').
"""

import html
import re
from pathlib import Path
from typing import List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm
from reportlab.pdfgen import canvas
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, HRFlowable


class NumberedCanvas(canvas.Canvas):
    """Canvas dua langkah (two-pass) untuk mencetak running header dan nomor halaman X dari Y."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._saved_page_states = []

    def showPage(self):
        self._saved_page_states.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        num_pages = len(self._saved_page_states)
        for state in self._saved_page_states:
            self.__dict__.update(state)
            self.draw_page_decorations(num_pages)
            super().showPage()
        super().save()

    def draw_page_decorations(self, page_count: int):
        self.saveState()
        self.setFont("Helvetica-Bold", 8)
        self.setFillColor(colors.HexColor("#1A365D"))

        # Running Header di tiap halaman
        header_text = "INHEALTH - Dokumen Internal"
        self.drawString(2 * cm, 28.2 * cm, header_text)
        self.setFont("Helvetica", 8)
        self.setFillColor(colors.HexColor("#718096"))
        self.drawRightString(A4[0] - 2 * cm, 28.2 * cm, "Enterprise Knowledge Base")

        # Garis pemisah Header
        self.setStrokeColor(colors.HexColor("#CBD5E0"))
        self.setLineWidth(0.6)
        self.line(2 * cm, 28.0 * cm, A4[0] - 2 * cm, 28.0 * cm)

        # Garis pemisah Footer
        self.line(2 * cm, 1.8 * cm, A4[0] - 2 * cm, 1.8 * cm)

        # Running Footer di tiap halaman
        page_text = f"Halaman {self._pageNumber} dari {page_count}"
        self.drawRightString(A4[0] - 2 * cm, 1.3 * cm, page_text)
        self.drawString(2 * cm, 1.3 * cm, "ClaimWise AI - PT Asuransi Jiwa Inhealth")

        self.restoreState()


def format_markdown_inline(text: str) -> str:
    """Mengonversi inline markdown (bold/italic) ke tag ReportLab yang valid dan aman."""
    escaped = html.escape(text)
    escaped = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", escaped)
    escaped = re.sub(r"\*(.+?)\*", r"<i>\1</i>", escaped)
    return escaped


def convert_markdown_to_pdf(source_md_path: Path, output_pdf_path: Path) -> int:
    """Mengonversi berkas markdown ke PDF korporat dengan layout resmi."""
    with open(source_md_path, "r", encoding="utf-8") as f:
        md_text = f.read()

    doc = SimpleDocTemplate(
        str(output_pdf_path),
        pagesize=A4,
        leftMargin=2 * cm,
        rightMargin=2 * cm,
        topMargin=2.5 * cm,
        bottomMargin=2.5 * cm,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "DocTitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=14,
        leading=18,
        textColor=colors.HexColor("#0D3B66"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "DocSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=11,
        leading=15,
        textColor=colors.HexColor("#1F4E79"),
        spaceAfter=8,
    )
    h1_style = ParagraphStyle(
        "Heading1_Custom",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=10,
        leading=14,
        textColor=colors.HexColor("#1A365D"),
        spaceBefore=8,
        spaceAfter=3,
    )
    h2_style = ParagraphStyle(
        "Heading2_Custom",
        parent=styles["Normal"],
        fontName="Helvetica-Bold",
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#2C3E50"),
        spaceBefore=6,
        spaceAfter=3,
    )
    body_style = ParagraphStyle(
        "Body_Custom",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#2D3748"),
        spaceAfter=5,
    )
    bullet_style = ParagraphStyle(
        "Bullet_Custom",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#2D3748"),
        leftIndent=12,
        spaceAfter=2,
    )

    story = []
    lines = md_text.splitlines()

    for line in lines:
        stripped = line.strip()
        if not stripped:
            continue

        if stripped.startswith("# "):
            text = format_markdown_inline(stripped[2:].strip())
            story.append(Paragraph(text, title_style))
        elif stripped.startswith("## "):
            text = format_markdown_inline(stripped[3:].strip())
            story.append(Paragraph(text, subtitle_style))
        elif stripped.startswith("### "):
            text = format_markdown_inline(stripped[4:].strip())
            story.append(Paragraph(text, h1_style))
        elif stripped.startswith("#### "):
            text = format_markdown_inline(stripped[5:].strip())
            story.append(Paragraph(text, h2_style))
        elif stripped == "---":
            story.append(Spacer(1, 4))
            story.append(HRFlowable(width="100%", thickness=0.8, color=colors.HexColor("#CBD5E0"), spaceAfter=5))
        elif stripped.startswith(("- ", "* ")):
            item_text = format_markdown_inline(stripped[2:].strip())
            story.append(Paragraph(f"&bull; {item_text}", bullet_style))
        elif re.match(r"^(\d+\.|\w+\.)\s+", stripped):
            item_text = format_markdown_inline(stripped)
            story.append(Paragraph(item_text, bullet_style))
        else:
            para_text = format_markdown_inline(stripped)
            story.append(Paragraph(para_text, body_style))

    doc.build(story, canvasmaker=NumberedCanvas)
    return doc.page


def generate_all_pdfs(source_dir: str = "data/corpus/source_for_pdf", target_dir: str = "data/corpus/raw") -> List[str]:
    """Mengonversi seluruh berkas markdown di source_dir ke target_dir."""
    src_path = Path(source_dir)
    tgt_path = Path(target_dir)
    tgt_path.mkdir(parents=True, exist_ok=True)

    generated = []
    md_files = sorted(src_path.glob("*.md"))

    print(f"Menemukan {len(md_files)} dokumen markdown untuk konversi PDF...")
    for md_file in md_files:
        pdf_name = md_file.stem + ".pdf"
        output_pdf = tgt_path / pdf_name
        convert_markdown_to_pdf(md_file, output_pdf)
        generated.append(str(output_pdf))
        print(f" Berhasil membuat: {output_pdf.name}")

    return generated


if __name__ == "__main__":
    generate_all_pdfs()
