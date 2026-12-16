"""Deterministische Markdown-, DOCX- und PDF-Exporte für StudyPilot."""

from __future__ import annotations

import importlib
import re
from dataclasses import dataclass
from io import BytesIO
from typing import Any

from . import analysis, compare


class ExportError(ValueError):
    """Ein Exportformat oder Exportinhalt ist ungültig."""


class ExportDependencyError(ExportError):
    """Eine optionale Exportbibliothek ist nicht installiert."""


@dataclass(frozen=True)
class ExportArtifact:
    content: bytes
    content_type: str
    extension: str


def _table_row(line: str) -> list[str]:
    cells = re.split(r"(?<!\\)\|", line.strip().strip("|"))
    return [cell.replace(r"\|", "|").strip() for cell in cells]


def analysis_to_markdown(value: dict[str, Any]) -> str:
    """Render the canonical twelve-section analysis in stable section order."""
    return "# Literatur-Analyse\n\n" + analysis.to_markdown(value).rstrip() + "\n"


def comparison_to_markdown(rows: list[dict[str, str]]) -> str:
    """Render a read-only comparison matrix as Markdown."""
    return "# Vergleichsmatrix\n\n" + compare.matrix_to_markdown(rows) + "\n"


def _docx(markdown: str) -> bytes:
    try:
        module = importlib.import_module("docx")
    except ImportError as error:
        raise ExportDependencyError(
            "DOCX-Export nicht verfügbar: optionale Abhängigkeit python-docx fehlt."
        ) from error

    document = module.Document()
    lines = markdown.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index].strip()
        if not line:
            index += 1
            continue
        if line.startswith("|"):
            table_lines = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                table_lines.append(lines[index].strip())
                index += 1
            rows = [
                _table_row(row)
                for row in table_lines
                if not re.fullmatch(r"\|?[\s:|-]+\|?", row)
            ]
            if rows:
                width = max(map(len, rows))
                table = document.add_table(rows=0, cols=width)
                for row in rows:
                    cells = table.add_row().cells
                    for cell_index, cell in enumerate(cells):
                        cell.text = row[cell_index] if cell_index < len(row) else ""
            continue
        heading = re.match(r"^(#{1,6})\s+(.*)$", line)
        if heading:
            document.add_heading(heading.group(2), level=min(len(heading.group(1)), 4))
        elif line.startswith("- "):
            document.add_paragraph(line[2:], style="List Bullet")
        else:
            document.add_paragraph(line)
        index += 1
    buffer = BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _pdf(markdown: str) -> bytes:
    try:
        platypus = importlib.import_module("reportlab.platypus")
        pagesizes = importlib.import_module("reportlab.lib.pagesizes")
        styles_module = importlib.import_module("reportlab.lib.styles")
        colors = importlib.import_module("reportlab.lib.colors")
        xml = importlib.import_module("xml.sax.saxutils")
    except ImportError as error:
        raise ExportDependencyError(
            "PDF-Export nicht verfügbar: optionale Abhängigkeit reportlab fehlt."
        ) from error

    styles = styles_module.getSampleStyleSheet()
    story = []
    page_size = (
        pagesizes.landscape(pagesizes.A4)
        if markdown.startswith("# Vergleichsmatrix")
        else pagesizes.A4
    )
    lines = markdown.splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        stripped = line.strip()
        if not stripped:
            story.append(platypus.Spacer(1, 6))
        elif stripped.startswith("|"):
            rows = []
            while index < len(lines) and lines[index].strip().startswith("|"):
                row = _table_row(lines[index])
                if not all(re.fullmatch(r"[\s:-]+", cell) for cell in row):
                    rows.append([xml.escape(cell) for cell in row])
                index += 1
            if rows:
                widths = max(map(len, rows))
                padded_rows = [
                    [
                        platypus.Paragraph(cell, styles["BodyText"])
                        for cell in row + [""] * (widths - len(row))
                    ]
                    for row in rows
                ]
                column_width = (page_size[0] - 72) / widths
                table = platypus.Table(
                    padded_rows,
                    colWidths=[column_width] * widths,
                    repeatRows=1,
                )
                table.setStyle(
                    platypus.TableStyle(
                        [
                            ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#777777")),
                            (
                                "BACKGROUND",
                                (0, 0),
                                (-1, 0),
                                colors.HexColor("#EEEEEE"),
                            ),
                            ("VALIGN", (0, 0), (-1, -1), "TOP"),
                        ]
                    )
                )
                story.append(table)
            continue
        elif stripped.startswith("# "):
            story.append(platypus.Paragraph(xml.escape(stripped[2:]), styles["Title"]))
        elif stripped.startswith("## "):
            story.append(platypus.Paragraph(xml.escape(stripped[3:]), styles["Heading2"]))
        elif stripped.startswith("- "):
            story.append(
                platypus.Paragraph(
                    "• " + xml.escape(stripped[2:]),
                    styles["BodyText"],
                )
            )
        else:
            story.append(platypus.Paragraph(xml.escape(stripped), styles["BodyText"]))
        index += 1

    buffer = BytesIO()
    platypus.SimpleDocTemplate(buffer, pagesize=page_size).build(story)
    return buffer.getvalue()


def render_export(markdown: str, file_format: str) -> ExportArtifact:
    """Render Markdown to bytes, loading optional libraries only when requested."""
    if not isinstance(markdown, str):
        raise ExportError("Exportinhalt muss Text sein.")
    if file_format == "md":
        return ExportArtifact(markdown.encode("utf-8"), "text/markdown; charset=utf-8", "md")
    if file_format == "docx":
        return ExportArtifact(
            _docx(markdown),
            "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            "docx",
        )
    if file_format == "pdf":
        return ExportArtifact(_pdf(markdown), "application/pdf", "pdf")
    raise ExportError("Format muss md, docx oder pdf sein.")


def export_analysis(value: dict[str, Any], file_format: str) -> ExportArtifact:
    return render_export(analysis_to_markdown(value), file_format)


def export_comparison(
    rows: list[dict[str, str]],
    file_format: str,
) -> ExportArtifact:
    return render_export(comparison_to_markdown(rows), file_format)
