"""Build the editable project report from its Markdown source.

Run with a Python environment containing python-docx:
    python reports/build_report.py
"""

from __future__ import annotations

import re
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION_START
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt


HERE = Path(__file__).resolve().parent
SOURCE = HERE / "NL2SQL_Project_Report.md"
OUTPUT = HERE / "NL2SQL_Project_Report.docx"
PAGE_MARKER = "<!-- PAGE -->"
BODY_MARKER = "<!-- PAGE:BODY -->"


def set_page_number_format(section, fmt: str, start: int | None = None) -> None:
    element = section._sectPr.find(qn("w:pgNumType"))
    if element is None:
        element = OxmlElement("w:pgNumType")
        section._sectPr.append(element)
    element.set(qn("w:fmt"), fmt)
    if start is not None:
        element.set(qn("w:start"), str(start))


def add_page_field(paragraph) -> None:
    field = OxmlElement("w:fldSimple")
    field.set(qn("w:instr"), "PAGE")
    paragraph._p.append(field)


def set_section(section, fmt: str, start: int) -> None:
    section.page_width = Inches(8.27)
    section.page_height = Inches(11.69)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.footer_distance = Inches(0.45)
    section.footer.is_linked_to_previous = False
    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    footer.style = "Normal"
    add_page_field(footer)
    set_page_number_format(section, fmt, start)


def add_formatted(paragraph, content: str) -> None:
    """Handle the small inline Markdown subset used by this report."""
    for chunk in re.split(r"(\*\*[^*]+\*\*|`[^`]+`)", content):
        if not chunk:
            continue
        if chunk.startswith("**") and chunk.endswith("**"):
            paragraph.add_run(chunk[2:-2]).bold = True
        elif chunk.startswith("`") and chunk.endswith("`"):
            run = paragraph.add_run(chunk[1:-1])
            run.font.name = "Courier New"
            run.font.size = Pt(10)
        else:
            paragraph.add_run(chunk)


def add_text(document, text: str, cover: bool = False) -> None:
    paragraph = document.add_paragraph(style="Normal")
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER if cover else WD_ALIGN_PARAGRAPH.JUSTIFY
    for index, line in enumerate(text.split("\n")):
        if index:
            paragraph.add_run().add_break()
        add_formatted(paragraph, line.rstrip())


def add_table(document, rows: list[str]) -> None:
    cells = [[part.strip() for part in row.strip().strip("|").split("|")] for row in rows]
    cells = [row for row in cells if not all(re.fullmatch(r":?-+:?", item or "") for item in row)]
    table = document.add_table(rows=len(cells), cols=max(len(row) for row in cells))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    for row_index, row in enumerate(cells):
        for col_index, value in enumerate(row):
            cell = table.cell(row_index, col_index)
            cell.text = ""
            para = cell.paragraphs[0]
            add_formatted(para, value)
            for run in para.runs:
                run.font.size = Pt(9.5)
                if row_index == 0:
                    run.bold = True
    document.add_paragraph().paragraph_format.space_after = Pt(0)


def add_code(document, lines: list[str]) -> None:
    paragraph = document.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.LEFT
    paragraph.paragraph_format.left_indent = Inches(0.2)
    paragraph.paragraph_format.space_after = Pt(7)
    run = paragraph.add_run("\n".join(lines))
    run.font.name = "Courier New"
    run.font.size = Pt(9)


def build() -> None:
    text = SOURCE.read_text(encoding="utf-8")
    assert text.count(BODY_MARKER) == 1
    document = Document()
    normal = document.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(12)
    normal.paragraph_format.line_spacing = 1.25
    normal.paragraph_format.space_after = Pt(8)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    for name, size, italic in (("Title", 18, False), ("Heading 1", 14, False), ("Heading 2", 12, True)):
        style = document.styles[name]
        style.font.name = "Times New Roman"
        style.font.size = Pt(size)
        style.font.bold = not italic
        style.font.italic = italic
        style.paragraph_format.space_before = Pt(10)
        style.paragraph_format.space_after = Pt(10)
    set_section(document.sections[0], "lowerRoman", 1)

    lines = text.splitlines()
    buffer: list[str] = []
    code: list[str] = []
    table: list[str] = []
    in_code = False
    is_cover = True
    body_pages = 0

    def flush() -> None:
        nonlocal buffer, table
        if buffer:
            add_text(document, "\n".join(buffer), cover=is_cover)
            buffer = []
        if table:
            add_table(document, table)
            table = []

    for line in lines:
        line = line.rstrip()
        if line.startswith("```"):
            flush()
            if in_code:
                add_code(document, code)
                code = []
            in_code = not in_code
            continue
        if in_code:
            code.append(line)
            continue
        if line == PAGE_MARKER:
            flush()
            document.add_page_break()
            is_cover = False
            if body_pages:
                body_pages += 1
            continue
        if line == BODY_MARKER:
            flush()
            section = document.add_section(WD_SECTION_START.NEW_PAGE)
            set_section(section, "decimal", 1)
            is_cover = False
            body_pages = 1
            continue
        if line.startswith("| "):
            if buffer:
                flush()
            table.append(line)
            continue
        if table:
            flush()
        if line.startswith("# "):
            flush()
            title = line[2:]
            style = "Title" if is_cover else "Heading 1"
            heading = document.add_paragraph(style=style)
            heading.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_formatted(heading, title)
            continue
        if line.startswith("## "):
            flush()
            heading = document.add_paragraph(style="Heading 2")
            add_formatted(heading, line[3:])
            continue
        if not line:
            flush()
            continue
        buffer.append(line)
    flush()
    document.core_properties.title = "Natural Language to SQL for Hospital Data Analysis"
    document.core_properties.subject = "Phase 2 undergraduate project work report"
    document.core_properties.keywords = "NL2SQL, healthcare, Streamlit, MySQL"
    document.save(OUTPUT)
    print(f"Created {OUTPUT} with {body_pages} numbered body pages and six preliminary pages")


if __name__ == "__main__":
    build()
