## @file render.py
#  @brief Рендеринг отчёта ЛР5 в DOCX и HTML
#  @author Арсланов В.Д.
#  @date 2026-10-05
#  @version 1.0

import html
import os
from pathlib import Path

from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

INK = RGBColor(0x16, 0x20, 0x2B)
MUTED = RGBColor(0x55, 0x60, 0x6D)


def _set_cell_background(cell, color: str):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    tc_pr.append(shd)


def _set_paragraph_background(paragraph, color: str):
    p_pr = paragraph._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), color)
    p_pr.append(shd)


def _repeat_header(row):
    tr_pr = row._tr.get_or_add_trPr()
    header = OxmlElement("w:tblHeader")
    header.set(qn("w:val"), "true")
    tr_pr.append(header)


def _add_page_number(paragraph):
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)


def _style_run(run, size=13, bold=False, italic=False, font="Times New Roman",
               color=INK):
    run.font.name = font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = color
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font)


def _setup_document():
    doc = Document()
    section = doc.sections[0]
    section.page_width = Cm(21)
    section.page_height = Cm(29.7)
    section.left_margin = Cm(2.5)
    section.right_margin = Cm(1.5)
    section.top_margin = Cm(2.0)
    section.bottom_margin = Cm(2.0)
    style = doc.styles["Normal"]
    style.font.name = "Times New Roman"
    style.font.size = Pt(13)
    style.element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    fmt = style.paragraph_format
    fmt.line_spacing = 1.35
    fmt.space_after = Pt(4)
    fmt.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    footer = section.footer.paragraphs[0]
    footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _add_page_number(footer)
    return doc


def _title_page(doc, data):
    for line in data["ministry"]:
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(0)
        _style_run(paragraph.add_run(line), size=12)
    for _ in range(4):
        doc.add_paragraph()
    for line, size, bold in data["title"]:
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(4)
        _style_run(paragraph.add_run(line), size=size, bold=bold)
    doc.add_paragraph()
    for line in data["team"]:
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(0)
        _style_run(paragraph.add_run(line), size=12)
    for _ in range(3):
        doc.add_paragraph()
    for line in data["meta"]:
        paragraph = doc.add_paragraph()
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(0)
        _style_run(paragraph.add_run(line), size=12)
    for _ in range(2):
        doc.add_paragraph()
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    _style_run(paragraph.add_run(data["city"]), size=12)
    doc.add_page_break()


def _heading(doc, text, level):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.keep_with_next = True
    if level == 1:
        paragraph.paragraph_format.space_before = Pt(14)
        paragraph.paragraph_format.space_after = Pt(6)
        _style_run(paragraph.add_run(text), size=15, bold=True)
    else:
        paragraph.paragraph_format.space_before = Pt(10)
        paragraph.paragraph_format.space_after = Pt(4)
        _style_run(paragraph.add_run(text), size=13.5, bold=True)
    return paragraph


def _paragraph(doc, text):
    paragraph = doc.add_paragraph()
    paragraph.paragraph_format.first_line_indent = Cm(1.25)
    _style_run(paragraph.add_run(text), size=13)
    return paragraph


def _bullets(doc, items):
    for item in items:
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.left_indent = Cm(1.0)
        paragraph.paragraph_format.first_line_indent = Cm(-0.45)
        paragraph.paragraph_format.space_after = Pt(2)
        paragraph.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        _style_run(paragraph.add_run("•  " + item), size=13)


def _table(doc, data):
    caption = doc.add_paragraph()
    caption.paragraph_format.space_before = Pt(8)
    caption.paragraph_format.space_after = Pt(3)
    caption.paragraph_format.keep_with_next = True
    _style_run(caption.add_run(data["caption"]), size=11, italic=True,
               color=MUTED)

    table = doc.add_table(rows=1, cols=len(data["headers"]))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    widths = data.get("widths") or [1] * len(data["headers"])
    header_row = table.rows[0]
    _repeat_header(header_row)
    for index, text in enumerate(data["headers"]):
        cell = header_row.cells[index]
        cell.width = Cm(data["total_width"] * widths[index] / sum(widths))
        _set_cell_background(cell, "E8EEF7")
        paragraph = cell.paragraphs[0]
        paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
        paragraph.paragraph_format.space_after = Pt(0)
        _style_run(paragraph.add_run(text), size=10.5, bold=True)
    for row_values in data["rows"]:
        cells = table.add_row().cells
        for index, text in enumerate(row_values):
            cells[index].width = Cm(
                data["total_width"] * widths[index] / sum(widths)
            )
            paragraph = cells[index].paragraphs[0]
            paragraph.paragraph_format.space_after = Pt(0)
            paragraph.alignment = (
                WD_ALIGN_PARAGRAPH.CENTER
                if data.get("center") == index else WD_ALIGN_PARAGRAPH.LEFT
            )
            _style_run(paragraph.add_run(str(text)), size=10.5)
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def _image(doc, data):
    paragraph = doc.add_paragraph()
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    paragraph.paragraph_format.keep_with_next = True
    paragraph.add_run().add_picture(str(data["path"]), width=Cm(data["width"]))
    caption = doc.add_paragraph()
    caption.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.space_after = Pt(8)
    _style_run(caption.add_run(data["caption"]), size=11, italic=True,
               color=MUTED)


def _code(doc, text):
    for line in text.splitlines():
        paragraph = doc.add_paragraph()
        paragraph.paragraph_format.left_indent = Cm(0.8)
        paragraph.paragraph_format.space_after = Pt(0)
        paragraph.paragraph_format.line_spacing = 1.0
        _set_paragraph_background(paragraph, "F4F6F8")
        _style_run(paragraph.add_run(line or " "), size=9, font="Consolas")
    doc.add_paragraph().paragraph_format.space_after = Pt(2)


def render_docx(blocks, path):
    doc = _setup_document()
    for kind, data in blocks:
        if kind == "titlepage":
            _title_page(doc, data)
        elif kind == "toc":
            _heading(doc, "СОДЕРЖАНИЕ", 1)
            for line in data:
                paragraph = doc.add_paragraph()
                paragraph.paragraph_format.space_after = Pt(1)
                _style_run(paragraph.add_run(line), size=12)
            doc.add_page_break()
        elif kind == "h1":
            _heading(doc, data, 1)
        elif kind == "h2":
            _heading(doc, data, 2)
        elif kind == "p":
            _paragraph(doc, data)
        elif kind == "bullets":
            _bullets(doc, data)
        elif kind == "table":
            _table(doc, data)
        elif kind == "image":
            _image(doc, data)
        elif kind == "code":
            _code(doc, data)
        elif kind == "pagebreak":
            doc.add_page_break()
    doc.save(str(path))


def render_html(blocks, path):
    parts = [_HTML_HEAD]
    for kind, data in blocks:
        if kind == "titlepage":
            parts.append('<div class="title-page">')
            for line in data["ministry"]:
                parts.append(f'<p class="small">{html.escape(line)}</p>')
            parts.append('<div class="title-gap"></div>')
            for line, size, bold in data["title"]:
                weight = "bold" if bold else "normal"
                parts.append(
                    f'<p style="font-size:{size}pt;font-weight:{weight}">'
                    f'{html.escape(line)}</p>'
                )
            parts.append('<div class="title-gap"></div>')
            for line in data["team"]:
                parts.append(f'<p class="small">{html.escape(line)}</p>')
            parts.append('<div class="title-gap"></div>')
            for line in data["meta"]:
                parts.append(f'<p class="small">{html.escape(line)}</p>')
            parts.append(f'<p class="city">{html.escape(data["city"])}</p>')
            parts.append("</div>")
        elif kind == "toc":
            parts.append("<h1>СОДЕРЖАНИЕ</h1>")
            parts.append('<div class="toc">')
            for line in data:
                parts.append(f"<p>{html.escape(line)}</p>")
            parts.append("</div>")
            parts.append('<div class="page-break"></div>')
        elif kind == "h1":
            parts.append(f"<h1>{html.escape(data)}</h1>")
        elif kind == "h2":
            parts.append(f"<h2>{html.escape(data)}</h2>")
        elif kind == "p":
            parts.append(f"<p>{html.escape(data)}</p>")
        elif kind == "bullets":
            parts.append("<ul>")
            for item in data:
                parts.append(f"<li>{html.escape(item)}</li>")
            parts.append("</ul>")
        elif kind == "table":
            parts.append(f'<p class="caption">{html.escape(data["caption"])}</p>')
            parts.append("<table>")
            parts.append("<thead><tr>")
            for text in data["headers"]:
                parts.append(f"<th>{html.escape(text)}</th>")
            parts.append("</tr></thead><tbody>")
            for row in data["rows"]:
                parts.append("<tr>")
                for text in row:
                    parts.append(f"<td>{html.escape(str(text))}</td>")
                parts.append("</tr>")
            parts.append("</tbody></table>")
        elif kind == "image":
            src = os.path.relpath(
                Path(data["path"]).resolve(), Path(path).resolve().parent
            ).replace(os.sep, "/")
            parts.append('<div class="figure">')
            parts.append(f'<img src="{src}" alt="">')
            parts.append(
                f'<p class="caption">{html.escape(data["caption"])}</p>'
            )
            parts.append("</div>")
        elif kind == "code":
            parts.append(f"<pre>{html.escape(data)}</pre>")
        elif kind == "pagebreak":
            parts.append('<div class="page-break"></div>')
    parts.append("</body></html>")
    Path(path).write_text("\n".join(parts), encoding="utf-8")


_HTML_HEAD = """<!DOCTYPE html>
<html lang="ru"><head><meta charset="utf-8"><title>ЛР5 — АрендаТех</title>
<style>
  @page { size: A4; margin: 20mm 15mm 20mm 25mm; }
  * { box-sizing: border-box; }
  body { font-family: "Times New Roman", serif; font-size: 13pt;
         line-height: 1.38; color: #16202b; text-align: justify;
         -webkit-print-color-adjust: exact; print-color-adjust: exact; }
  .title-page { page-break-after: always; text-align: center; padding-top: 18mm; }
  .title-page p { margin: 3px 0; text-align: center; }
  .title-page .small { font-size: 12pt; }
  .title-page .city { font-size: 12pt; margin-top: 60mm; }
  .title-gap { height: 18mm; }
  h1 { font-size: 15pt; margin: 16px 0 8px; text-align: left; }
  h2 { font-size: 13.5pt; margin: 14px 0 6px; text-align: left; }
  p { margin: 0 0 6px; text-indent: 1.25cm; overflow-wrap: anywhere; }
  p.caption, .figure p.caption { text-indent: 0; font-style: italic;
       color: #55606d; font-size: 10.5pt; text-align: center; margin: 4px 0 10px; }
  ul { margin: 4px 0 8px 1.2cm; padding: 0; overflow-wrap: anywhere; }
  li { margin: 0 0 3px; }
  table { width: 100%; border-collapse: collapse; margin: 4px 0 12px;
          font-size: 10.5pt; page-break-inside: auto; }
  th, td { border: 1px solid #8f9aa7; padding: 4px 6px; vertical-align: top;
           text-align: left; }
  th { background: #e8eef7; text-align: center; font-weight: bold; }
  tr { page-break-inside: avoid; }
  pre { font-family: "Consolas", "Menlo", monospace; font-size: 9pt;
        background: #f4f6f8; border-left: 3px solid #1f4e8c;
        padding: 8px 10px; margin: 6px 0 12px; white-space: pre-wrap;
        line-height: 1.25; text-align: left; page-break-inside: avoid; }
  .figure { text-align: center; margin: 8px 0 14px; page-break-inside: avoid; }
  .figure img { max-width: 100%; max-height: 190mm; }
  .toc p { text-indent: 0; margin: 2px 0; }
  .page-break { page-break-after: always; }
</style></head><body>
"""
