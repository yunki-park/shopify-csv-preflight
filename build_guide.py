"""Render the printable user guide and release test report from guide/*.md.

Build-only dependency: pip install reportlab==4.4.10
"""

from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.lib.colors import HexColor, white
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import Paragraph

ROOT = Path(__file__).resolve().parent
GUIDE = ROOT / "guide"
INK = "#162A29"
TEAL = "#00685A"
PAPER = "#F7FAF8"

STYLES = {
    "#": ("Helvetica-Bold", 33, 36, 16),
    "##": ("Helvetica-Bold", 16, 20, 8),
    "###": ("Helvetica-Bold", 12, 15, 4),
    "@": ("Helvetica-Bold", 9, 13, 16),
    "body": ("Helvetica", 10.5, 14, 9),
}


def render_pdf(source):
    """Read page breaks, headings, paragraphs and fenced blocks from Markdown."""
    canvas = Canvas(str(source.with_suffix(".pdf")), pagesize=letter, invariant=1)
    canvas.setTitle(source.stem if source.stem == "Test-Report" else "CSV Preflight User Guide")
    canvas.setAuthor("CSV Preflight")
    width, height = letter
    margin = 56
    content_width = width - 2 * margin
    for number, page in enumerate(source.read_text(encoding="utf-8").split("\n---\n"), 1):
        canvas.setFillColor(HexColor(PAPER))
        canvas.rect(0, 0, width, height, fill=1, stroke=0)
        canvas.setFillColor(HexColor(TEAL))
        canvas.rect(0, height - 10, width, 10, fill=1, stroke=0)
        canvas.setFont("Helvetica-Bold", 9)
        canvas.drawString(margin, 32, "CSV PREFLIGHT")
        canvas.drawRightString(width - margin, 32, f"{number:02d}")
        y = height - 51
        for block in page.strip().split("\n\n"):
            lines = block.splitlines()
            if lines[0].startswith("```"):
                code = lines[1:-1]
                box_height = len(code) * 13 + 17
                canvas.setFillColor(HexColor(INK))
                canvas.roundRect(margin, y - box_height, content_width, box_height, 5, fill=1, stroke=0)
                canvas.setFillColor(white)
                canvas.setFont("Courier", 9)
                for index, line in enumerate(code):
                    if canvas.stringWidth(line, "Courier", 9) > content_width - 24:
                        raise ValueError(f"Code line too wide on page {number}: {line}")
                    canvas.drawString(margin + 12, y - 13 - index * 13, line)
                y -= box_height + 10
                continue
            for line in lines:
                marker, _, value = line.partition(" ")
                if marker not in STYLES:
                    marker, value = "body", line
                font, size, leading, gap = STYLES[marker]
                style = ParagraphStyle(
                    marker, fontName=font, fontSize=size, leading=leading,
                    textColor=HexColor(TEAL if marker in {"@", "###"} else INK),
                    alignment=TA_LEFT,
                )
                paragraph = Paragraph(escape(value), style)
                _, used = paragraph.wrap(content_width, height)
                y -= used
                paragraph.drawOn(canvas, margin, y)
                y -= gap
        if y < 56:
            raise ValueError(f"{source.name} page {number} exceeds its frame by {56-y:.0f} pt")
        canvas.showPage()
    canvas.save()


if __name__ == "__main__":
    for name in ("Guide", "Test-Report"):
        render_pdf(GUIDE / f"{name}.md")
