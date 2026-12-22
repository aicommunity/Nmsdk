"""Собрать Word из Markdown аудита: build_word.py <выход.docx> <название> <подзаголовок> <файл.md>..."""
from pathlib import Path
import re, sys
from docx import Document
from docx.enum.section import WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

FONT = 'Times New Roman'
WIDTH = 16.5  # ширина текста, см
TITLE = ['']


def field(p, code):
    for kind, text in (('begin', None), (None, code), ('separate', None), ('text', '1'), ('end', None)):
        r = p.add_run(); e = OxmlElement('w:instrText' if kind is None else 'w:t' if kind == 'text' else 'w:fldChar')
        if kind in ('begin', 'separate', 'end'): e.set(qn('w:fldCharType'), kind)
        else: e.text = text; e.set(qn('xml:space'), 'preserve')
        r._r.append(e)


def inline(p, text, size=None, bold=False):
    """Жирный, код, ссылки. Адреса ссылок в печатный текст не выводятся."""
    text = re.sub(r'\[([^\]]+)\]\(([^)]+)\)', r'\1', text)
    for part in re.split(r'(\*\*.+?\*\*|`[^`]+`)', text):
        if not part: continue
        if part.startswith('**'):
            for q in re.split(r'(`[^`]+`)', part[2:-2]):
                if q: r = p.add_run(q.strip('`')); r.bold = True; r.font.name = 'Consolas' if q[0] == '`' else FONT; r.font.size = Pt((size or 12)-(1.5 if q[0] == '`' else 0))
            continue
        code = part.startswith('`'); r = p.add_run(part[1:-1] if code else part); r.bold = bold
        if code: r.font.name = 'Consolas'; r.font.size = Pt((size or 12)-1.5)
        elif size: r.font.size = Pt(size)


def shade(cell, color):
    e = OxmlElement('w:shd'); e.set(qn('w:val'), 'clear'); e.set(qn('w:color'), 'auto'); e.set(qn('w:fill'), color); cell._tc.get_or_add_tcPr().append(e)


def table(d, rows, align):
    n = len(rows[0]); t = d.add_table(len(rows), n); t.style = 'Table Grid'; t.alignment = WD_TABLE_ALIGNMENT.CENTER; t.autofit = False
    plain = lambda s: re.sub(r'\*\*|`|\[|\]\([^)]*\)', '', s)
    code = lambda s: set(w for c in re.findall(r'`([^`]+)`', s) for w in c.split())  # моноширинный шрифт мельче
    longest = [max((len(w)*(.74 if w.strip(',;') in code(r[j]) else 1) for r in rows for w in plain(r[j]).split()), default=1) for j in range(n)]
    total = [sum(len(plain(r[j])) for r in rows)/len(rows) for j in range(n)]
    size = 9.5 if n >= 6 else 10
    need = [max(1.2, .215*size/10*w+.5) for w in longest]; want = [max(a, min(9, .55*b**.75)) for a, b in zip(need, total)]
    spare = WIDTH-sum(need); extra = [max(0, b-a) for a, b in zip(need, want)]
    if spare > 0: w = [a+spare*(x/sum(extra) if sum(extra) else 1/n) for a, x in zip(need, extra)]
    else: w = [WIDTH*a/sum(need) for a in need]
    for i, r in enumerate(rows):
        for j in range(n):
            c = t.cell(i, j); c.width = Cm(w[j]); p = c.paragraphs[0]; f = p.paragraph_format; f.first_line_indent = Cm(0); f.space_after = Pt(1); f.space_before = Pt(1); f.line_spacing = 1
            p.alignment = WD_ALIGN_PARAGRAPH.RIGHT if align[j] == 'r' else WD_ALIGN_PARAGRAPH.LEFT; inline(p, r[j], size, bold=not i)
            if not i: shade(c, 'EDEDED')
        pr = t.rows[i]._tr.get_or_add_trPr(); e = OxmlElement('w:cantSplit'); pr.append(e)
        if not i: pr.append(OxmlElement('w:tblHeader'))
    grid = t._tbl.tblGrid
    for g, x in zip(grid.findall(qn('w:gridCol')), w): g.set(qn('w:w'), str(int(x*567)))
    p = d.add_paragraph(); p.paragraph_format.space_after = Pt(4); p.paragraph_format.line_spacing = .7


def body(d, path, first):
    lines = path.read_text('utf-8').split('\n'); i = 0
    while i < len(lines):
        s = lines[i]
        if not s.strip(): i += 1; continue
        if (m := re.match(r'(#+) (.*)', s)) and first and m[2].startswith(TITLE[0]): i += 1; continue
        if m := re.match(r'(#+) (.*)', s):
            lv = len(m[1]); p = d.add_heading(level=min(lv, 3)); inline(p, m[2])
            for r in p.runs: r.font.name = FONT; r.font.size = Pt({1: 16, 2: 13.5}.get(lv, 12)); r.font.color.rgb = RGBColor(0, 0, 0); r.bold = True
            if lv == 1 and not first: p.paragraph_format.page_break_before = True
            i += 1; continue
        if m := re.match(r'!\[([^\]]*)\]\(([^)]+)\)', s):
            p = d.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.first_line_indent = Cm(0); p.paragraph_format.keep_with_next = True
            from PIL import Image
            w, h = Image.open(path.parent/m[2]).size; p.add_run().add_picture(str(path.parent/m[2]), width=Cm(min(15.5, 11.5*w/h))); p._p.xpath('.//wp:docPr')[0].set('descr', m[1]); i += 1; continue
        if s.startswith('|'):
            rows = []
            while i < len(lines) and lines[i].startswith('|'): rows.append([c.strip() for c in lines[i].strip().strip('|').split('|')]); i += 1
            align = ['r' if c.endswith(':') else 'l' for c in rows[1]]; table(d, [rows[0]]+rows[2:], align); continue
        if m := re.match(r'( *)([*-]|\d+\.) (.*)', s):
            text = m[3]; ind = len(m[1]); i += 1
            while i < len(lines) and lines[i].strip() and not re.match(r' *([*-]|\d+\.) ', lines[i]) and not lines[i].startswith(('|', '#', '!')): text += ' '+lines[i].strip(); i += 1
            p = d.add_paragraph(); f = p.paragraph_format; f.left_indent = Cm(.9+.7*(ind > 1)); f.first_line_indent = Cm(-.6); f.space_after = Pt(3); f.tab_stops.add_tab_stop(Cm(.9+.7*(ind > 1)))
            p.add_run(('–' if m[2] in '*-' else m[2])+'\t'); inline(p, text); continue
        text = s.strip(); i += 1
        while i < len(lines) and lines[i].strip() and not re.match(r'(#|\||!\[| *[*-] | *\d+\. )', lines[i]): text += ' '+lines[i].strip(); i += 1
        p = d.add_paragraph(); inline(p, text)
        if text.startswith('Рисунок '): p.alignment = WD_ALIGN_PARAGRAPH.CENTER; p.paragraph_format.first_line_indent = Cm(0); p.paragraph_format.space_after = Pt(10)
        elif i < len(lines) and not lines[i].strip() and i+1 < len(lines) and lines[i+1].startswith('|'): p.paragraph_format.keep_with_next = True


def main(out, title, sub, *files):
    TITLE[0] = title; d = Document(); s = d.sections[0]; s.page_width, s.page_height = Cm(21), Cm(29.7); s.left_margin, s.right_margin, s.top_margin, s.bottom_margin = Cm(2.5), Cm(2), Cm(2), Cm(2)
    n = d.styles['Normal']; n.font.name = FONT; n.font.size = Pt(12); n.element.rPr.rFonts.set(qn('w:eastAsia'), FONT); n.element.rPr.rFonts.set(qn('w:cs'), FONT); n.paragraph_format.space_after = Pt(6); n.paragraph_format.line_spacing = 1.15
    for k, a, b in ((1, 18, 8), (2, 14, 6), (3, 10, 4)):
        h = d.styles[f'Heading {k}']; h.font.name = FONT; h.element.rPr.rFonts.set(qn('w:ascii'), FONT); h.element.rPr.rFonts.set(qn('w:hAnsi'), FONT); h.paragraph_format.space_before = Pt(a); h.paragraph_format.space_after = Pt(b); h.paragraph_format.keep_with_next = True
    d.core_properties.title = title; d.core_properties.author = ''; d.core_properties.language = 'ru-RU'
    p = d.add_paragraph(); r = p.add_run(title); r.bold = True; r.font.size = Pt(20); p.paragraph_format.space_after = Pt(4)
    p = d.add_paragraph(); r = p.add_run(sub); r.font.size = Pt(12); r.font.color.rgb = RGBColor(90, 90, 90); p.paragraph_format.space_after = Pt(14)
    f = s.footer.paragraphs[0]; f.alignment = WD_ALIGN_PARAGRAPH.CENTER; field(f, 'PAGE')
    for k, x in enumerate(files): body(d, Path(x), k == 0)
    d.save(out); print(out)


if __name__ == '__main__':
    main(*sys.argv[1:])
