"""Writes a finished report as a Word document."""

import io

import docx
from docx.enum.text import WD_COLOR_INDEX
from docx.opc.constants import RELATIONSHIP_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from backend.schemas import Outcome, ReportSentence


def to_docx(outcome: Outcome) -> bytes:
    report = outcome.report
    document = docx.Document()
    document.core_properties.author = "ResearchPilot AI"
    document.core_properties.title = report.title
    document.core_properties.comments = ""
    style = document.styles["Normal"]
    style.font.name, style.font.size = "Calibri", Pt(11)

    document.add_heading(_clean(report.title), level=0)
    question = document.add_paragraph()
    question.add_run("Question: ").bold = True
    question.add_run(_clean(report.question))

    if report.summary:
        document.add_heading("Summary", level=1)
        _sentences(document, report.summary)
    for section in report.sections:
        document.add_heading(_clean(section.heading), level=1)
        _sentences(document, section.sentences)
    if not report.sections:
        document.add_paragraph("No statement could be verified with the sources that were found.")

    if report.table:
        document.add_heading(_clean(report.table.caption), level=1)
        rows = [[*r.cells, _marks(r.citations)] for r in report.table.rows]
        _table(document, [*report.table.columns, "Sources"], rows)
    if report.disputed:
        document.add_heading("Where the sources disagree", level=1)
        for point in report.disputed:
            paragraph = document.add_paragraph(style="List Bullet")
            paragraph.add_run(f"{_clean(point.statement)} {_marks(point.citations)} ")
            paragraph.add_run("Against this: ").bold = True
            paragraph.add_run(f"“{_clean(point.against)}” {_marks(point.against_citations)}")
    if report.unanswered:
        document.add_heading("Not answered by the sources", level=1)
        for item in report.unanswered:
            document.add_paragraph(_clean(item), style="List Bullet")

    if report.references:
        document.add_heading("References", level=1)
    for reference in report.references:
        paragraph = document.add_paragraph()
        source = reference.source
        paragraph.add_run(f"[{reference.number}] {_clean(source.publisher)}. {_clean(source.title)}. ")
        if source.url:
            _link(paragraph, source.url)

    if outcome.claims:
        document.add_heading("Appendix: checked claims", level=1)
        numbers = {r.source.id: r.number for r in report.references}
        rows = [
            [
                c.text,
                c.verdict.capitalize(),
                _marks([numbers[e.source_id] for e in c.evidence]),
            ]
            for c in outcome.claims
        ]
        _table(document, ["Claim", "Verdict", "Sources"], rows, (4.2, 1.0, 0.8))

    buffer = io.BytesIO()
    document.save(buffer)
    return buffer.getvalue()


def _clean(text: str) -> str:
    """Text from web pages can hold control characters that are not allowed in a Word file."""
    return "".join(c for c in text if c in "\t\n" or (ord(c) >= 32 and c not in "\ufffe\uffff"))


def _marks(numbers: list[int]) -> str:
    return "".join(f"[{n}]" for n in dict.fromkeys(numbers))


def _sentences(document, sentences: list[ReportSentence]) -> None:
    paragraph = document.add_paragraph()
    for sentence in sentences:
        paragraph.add_run(_clean(sentence.text))
        mark = paragraph.add_run(_marks(sentence.citations))
        mark.font.superscript = True
        if sentence.disputed:
            mark.font.highlight_color = WD_COLOR_INDEX.YELLOW
        paragraph.add_run(" ")


def _table(document, columns: list[str], rows: list[list[str]], widths: tuple[float, ...] = ()) -> None:
    table = document.add_table(rows=1, cols=len(columns), style="Light Grid Accent 1")
    for cell, text in zip(table.rows[0].cells, columns, strict=True):
        cell.text = _clean(text)
    for row in rows:
        for cell, text in zip(table.add_row().cells, row, strict=True):
            cell.text = _clean(text)
    for row in table.rows:
        row._tr.get_or_add_trPr().append(OxmlElement("w:cantSplit"))
        for cell, width in zip(row.cells, widths, strict=False):
            cell.width = Inches(width)


def _link(paragraph, url: str) -> None:
    relation = paragraph.part.relate_to(url, RELATIONSHIP_TYPE.HYPERLINK, is_external=True)
    link = OxmlElement("w:hyperlink")
    link.set(qn("r:id"), relation)
    run = paragraph.add_run(_clean(url))
    run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x9E)
    run.font.underline = True
    link.append(run._r)
    paragraph._p.append(link)
