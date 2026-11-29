"""Build the dated v6 Classic/Branch drafts from maintained text and exact external figures.

The archived 103-page QA applies only to its original hashes. Every new build
starts without visual, editorial, scientific or release acceptance.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.metadata
import json
import platform
import re
import sys
from copy import deepcopy
from docx import Document
from docx.shared import Pt, Mm, Inches, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_TAB_ALIGNMENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from PIL import Image
REPOSITORY = Path(__file__).resolve().parents[4]
if __package__ in (None, ''):
    sys.path.insert(0, str(REPOSITORY))
sys.dont_write_bytecode = True
from Scripts.StructTrain.TimeLearner.publications.word_math import inline_math, sub, sup, scripts, absolute, group
from Scripts.StructTrain.TimeLearner.publications.gost_layout import GostDraftLayout
from Scripts.StructTrain.TimeLearner.publications.prepare_algorithm_inputs_v6 import load_recipe, inspect_recipe, prepare, digest

def md_sections(name):
    text = (manuscript / name).read_text(encoding='utf-8')
    result = {}
    current = None
    lines = []
    for line in text.splitlines():
        if line.startswith('## '):
            if current:
                result[current] = '\n'.join(lines).strip()
            current = line[3:]
            lines = []
        elif current:
            lines.append(line)
    if current:
        result[current] = '\n'.join(lines).strip()
    return result

def clean(text):
    text = re.sub('\\[([^\\]]+)\\]\\([^)]*\\)', '\\1', text)
    text = text.replace('`', '')
    for value in ['0,80,240,480', '0,20,240,480', '0,40,200,440']:
        text = text.replace(value, '; '.join(value.split(',')))
    text = text.replace('80,160,240', '80, 160 и 240')
    text = re.sub('\\d+(?:,\\d+){2,}', lambda m: '; '.join(m.group(0).split(',')), text)
    text = text.replace('от−', 'от −').replace('к+', 'к +').replace('остаток−', 'остаток −').replace('ошибка−', 'ошибка −')
    text = text.replace('TP1/FP6/FN0/TN1', '1 TP, 6 FP, 0 FN и 1 TN')
    text = re.sub('(?<=\\d)(?=(?:мс|МОм|Гц|кГц|с|пФ|нФ)(?:\\W|$))', '\xa0', text)
    text = re.sub('(?<=[А-Яа-яё])(?=\\d)', ' ', text)
    text = re.sub('(?<=\\d)(?=[А-Яа-яё])', ' ', text)
    return text

def formula_definitions():
    return {'Δᵢ⁻ =': [scripts('Δ', 'i', '−'), ' = ', scripts('τ', 'i', '−'), ' − ', scripts('τ', 'r', '+'), ';   ', scripts('Δ', 'i', '+'), ' = ', scripts('τ', 'i', '+'), ' − ', scripts('τ', 'r', '−')], 'Eₜ,ᵢ =': ['row', sub('E', 't,i'), ' = max', group(absolute(scripts('Δ', 'i', '−')), ', ', absolute(scripts('Δ', 'i', '+')))], 'eₐ,ᵢ =': [sub('e', 'a,i'), ' = ', sub('A', 'i'), ' − ', scripts('A', 'i', '(0)')], 'εₐ,ᵢ =': [sub('ε', 'a,i'), ' = ', sub('ε', 'абс'), ' + ', sub('ε', 'отн'), absolute(scripts('A', 'i', '(0)'))], 'Lпред =': [sub('L', 'пред'), ' = ', sub('L', 'b'), ' − ', ['fraction', ['row', sub('d', 'b'), group(sub('L', 'b'), ' − ', sub('L', 'a'))], ['row', sub('d', 'b'), ' − ', sub('d', 'a')]]], 'Rср =': [sub('R', 'ср'), ' = R* exp', group(['fraction', ['row', sub('ρ', 'a'), ' + ', sub('ρ', 'b')], '2'])], 'α =': ['α = min', group('3/4, max', group('1/4, ', ['fraction', absolute(sub('e', 'a')), ['row', absolute(sub('e', 'a')), ' + ', absolute(sub('e', 'b'))]]))], 'Rпред =': [sub('R', 'пред'), ' = R* exp', group('(1 − α)', sub('ρ', 'a'), ' + α', sub('ρ', 'b'))]}

class Report:

    def __init__(self, topology):
        self.topology = topology
        self.doc = Document()
        self.figures = []
        self.formulas = []
        self.table_records = []
        self.doc.styles.add_style('Псевдокод', 1)
        self.layout = GostDraftLayout(self.doc, profile)
        self.doc.core_properties.title = 'Структурно параметрическое обучение нейрона с независимыми дендритами' if topology == 'Classic' else 'Структурно параметрическое обучение нейрона с общей дендритной ветвью'
        self.doc.core_properties.subject = 'Методы измерения и результаты распознавания временных паттернов'
        self.doc.core_properties.author = ''
        self.doc.core_properties.last_modified_by = ''
        for s in self.doc.styles:
            if s.type == 1 and s.name in ['Normal', 'Title', 'Subtitle', 'Heading 1', 'Heading 2', 'Caption', 'Псевдокод']:
                s.font.color.rgb = RGBColor(0, 0, 0)
        self.doc.styles['Normal'].paragraph_format.widow_control = True
        self.doc.styles['Title'].font.size = Pt(16)
        self.doc.styles['Title'].font.bold = True
        self.doc.styles['Title'].paragraph_format.space_after = Pt(20)
        self.doc.styles['Caption'].font.size = Pt(12)
        self.doc.styles['Caption'].paragraph_format.space_before = Pt(4)
        self.doc.styles['Caption'].paragraph_format.space_after = Pt(4)
        settings = self.doc.settings.element
        do_not = OxmlElement('w:doNotHyphenateCaps')
        settings.append(do_not)

    def p(self, text, style=None):
        value = clean(text)
        if 't₁,…,tₘ' in value:
            before, after = value.split('t₁,…,tₘ', 1)
            p = self.doc.add_paragraph(style=style)
            p.add_run(before)
            inline_math(p, sub('t', '1'), ', …, ', sub('t', 'M'))
            p.add_run(after)
        else:
            p = self.doc.add_paragraph(value, style)
        previous = p._p.getprevious()
        if previous is not None and previous.tag == qn('w:tbl'):
            p.paragraph_format.space_before = Pt(7)
        return p

    def h(self, text, level=1):
        return self.layout.heading(text, level)

    def equation(self, values):
        p = self.doc.add_paragraph()
        p.paragraph_format.first_line_indent = Mm(0)
        inline_math(p, *values)
        self.layout.number_equation(p)
        p.paragraph_format.space_before = Pt(12)
        p.paragraph_format.space_after = Pt(12)
        p.paragraph_format.keep_with_next = True
        self.formulas.append(len(self.formulas) + 1)

    def table(self, title, headers, rows, widths=None):
        n = self.layout.tables + 1
        ref = self.p(f'В таблице {n} сопоставлены {title[0].lower() + title[1:]}.')
        ref.paragraph_format.keep_with_next = True
        self.layout.table_caption(title)
        t = self.doc.add_table(rows=1, cols=len(headers))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        t.autofit = False
        widths = widths or [165 / len(headers)] * len(headers)
        for col, w in zip(t.columns, widths):
            col.width = Mm(w)
        for c, s in zip(t.rows[0].cells, headers):
            c.text = clean(s)
        t.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
        for row in rows:
            for c, s in zip(t.add_row().cells, row):
                c.text = clean(str(s))
        borders = OxmlElement('w:tblBorders')
        for key in ['top', 'left', 'bottom', 'right', 'insideH', 'insideV']:
            x = OxmlElement('w:' + key)
            x.set(qn('w:val'), 'single')
            x.set(qn('w:sz'), '4')
            x.set(qn('w:color'), 'D9D9D9')
            borders.append(x)
        t._tbl.tblPr.append(borders)
        for ri, row in enumerate(t.rows):
            row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
            for ci, c in enumerate(row.cells):
                c.width = Mm(widths[ci])
                c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
                pr = c._tc.get_or_add_tcPr()
                m = OxmlElement('w:tcMar')
                for key, val in [('top', 65), ('bottom', 65), ('left', 80), ('right', 80)]:
                    x = OxmlElement('w:' + key)
                    x.set(qn('w:w'), str(val))
                    x.set(qn('w:type'), 'dxa')
                    m.append(x)
                pr.append(m)
                if ri == 0:
                    x = OxmlElement('w:shd')
                    x.set(qn('w:fill'), 'EEEEEE')
                    pr.append(x)
                for p in c.paragraphs:
                    p.paragraph_format.first_line_indent = Mm(0)
                    p.paragraph_format.line_spacing = 1
                    p.paragraph_format.space_before = Pt(2)
                    p.paragraph_format.space_after = Pt(2)
                    p.paragraph_format.keep_with_next = ri < len(t.rows) - 1
                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT if ci == 0 else WD_ALIGN_PARAGRAPH.CENTER
                    for r in p.runs:
                        r.font.size = Pt(12)
                        r.bold = ri == 0
        self.table_records.append(title)

    def figure(self, name, caption, before, after, source=None, max_height=5.8, new=False):
        path = ROOT / ('new-diagrams-v2' if new else 'figures') / name
        number = len(self.figures) + 1
        self.p(before.replace('{number}', str(number)))
        with Image.open(path) as im:
            w, h = im.size
        scale = min(6.49 / w, max_height / h)
        p = self.p('')
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent = Mm(0)
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(3)
        p.paragraph_format.keep_with_next = True
        r = p.add_run()
        r.add_picture(str(path), width=Inches(w * scale), height=Inches(h * scale))
        dp = r._r.find('.//' + qn('wp:docPr'))
        dp.set('descr', caption)
        cap = self.p(f'Рисунок {number} — {caption}', 'Caption')
        cap.paragraph_format.keep_with_next = source is not None
        cap.paragraph_format.keep_together = True
        if source:
            src = self.p(f'Источник измерений [{source}]', 'Caption')
            src.paragraph_format.keep_together = True
        self.p(after)
        self.figures.append(dict(number=number, caption=caption, file=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest(), source=source))

    def diagram(self, ident, max_height=5.8):
        x = diagram_prose[ident]
        self.figure(ident + '.png', x['caption'], x['before'], x['after'], max_height=max_height)

    def text(self, text, remap=None):
        if remap:
            for a, b in remap.items():
                text = text.replace('[' + str(a) + ']', '[X' + str(b) + ']')
            text = text.replace('[X', '[')
        chunks = re.split('\\n\\s*\\n', text)
        pending_title = None
        for chunk in chunks:
            chunk = chunk.strip()
            if not chunk:
                continue
            if chunk.startswith('Таблица —'):
                pending_title = chunk.split('—', 1)[1].strip()
                continue
            if chunk.startswith('|'):
                rows = [x.strip().strip('|').split('|') for x in chunk.splitlines()]
                rows = [[v.strip() for v in row] for row in rows]
                widths = None
                if pending_title and pending_title.startswith('Измерения при настройке') and (len(rows[0]) == 5):
                    widths = [39, 16, 28, 41, 41]
                    supers = str.maketrans('0123456789-', '⁰¹²³⁴⁵⁶⁷⁸⁹⁻')
                    for row in rows[2:]:
                        value = float(row[-1].replace('−', '-').replace(',', '.'))
                        if value:
                            mantissa, exponent = format(value, '.5e').split('e')
                            row[-1] = mantissa.replace('.', ',').replace('-', '−') + '·10' + str(int(exponent)).translate(supers)
                self.table(pending_title or 'Измеренные значения', rows[0], rows[2:], widths)
                pending_title = None
                continue
            line = ' '.join(chunk.splitlines())
            found = False
            for prefix, expression in FORMULAS.items():
                if line.startswith(prefix):
                    self.equation(expression if not (expression and expression[0] == 'row') else expression[1:])
                    found = True
                    break
            if found:
                continue
            if line.startswith('L = (241,1,121,1)'):
                self.equation(['L = (241, 1, 121, 1),   n = (13, 1, 8, 1)'])
                continue
            self.p(line)

    def subsection(self, title, text, remap=None):
        self.h(title, 2)
        self.text(text, remap)

    def save(self):
        path = ROOT / 'docx' / ('TimeLearner' + self.topology + 'Algorithms.ru.docx')
        self.doc.save(path)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        return dict(topology=self.topology, document=str(path), sha256=digest, render_directory=str(ROOT / 'qa' / ('pages-' + self.topology.lower() + '-' + digest[:12])), bytes=path.stat().st_size, figures=self.figures, equations=len(self.formulas), tables=len(self.table_records))

def methods(r):
    r.h(NARRATIVE['t_c6f78e58da71739a'])
    r.subsection(NARRATIVE['t_1075336fe7d47c34'], COMMON[NARRATIVE['t_355a50e113e84d61']])
    r.p(NARRATIVE['t_97a4ff918c9a3055'])
    r.subsection(NARRATIVE['t_d132fc28e87cc0ba'], COMMON[NARRATIVE['t_e663e53668bd4f3e']])
    r.figure('assigned-peak.png', NARRATIVE['t_b2cbf6e17f1b8a52'], NARRATIVE['t_c503a414457eb7dc'], NARRATIVE['t_55c1730df12217cb'], 4, max_height=3.4)
    r.figure('merged-peaks.png', NARRATIVE['t_89d9d62f87694302'], NARRATIVE['t_450368c46e2c90be'], NARRATIVE['t_1faa0fc6d97ccf86'], 4, max_height=4.6)
    r.figure('separate-early-peak.png', NARRATIVE['t_175481e883aaa77f'], NARRATIVE['t_2acf09bc520dc7b4'], NARRATIVE['t_163db4faea102e4d'], 4, max_height=3.7)
    r.figure('missing-peak.png', NARRATIVE['t_0a0f1dc11636665e'], NARRATIVE['t_7696cc24800070d6'], NARRATIVE['t_2f73ca5ad00cc25b'], 4, max_height=3.7)
    r.figure('incomplete-window.png', NARRATIVE['t_bed951527026c0fd'], NARRATIVE['t_c304c688b5a087cc'], NARRATIVE['t_99e11c68d1f6e156'], 4, max_height=3.5)
    r.h(NARRATIVE['t_f09313fa52ca4ec3'])
    r.p(NARRATIVE['t_9962668f0debe82f'])
    r.subsection(NARRATIVE['t_ff72d59797079aaf'], COMMON[NARRATIVE['t_4a2fcc1617d23a18']])
    r.p(NARRATIVE['t_8a0fe4e77ec4fda9'])
    r.figure('local-search.png', NARRATIVE['t_ef260de6b17c47b6'], NARRATIVE['t_684c21dc41d76421'], NARRATIVE['t_f78132855cb0bc5f'], new=True, max_height=7.7)
    r.subsection(NARRATIVE['t_adc020e057891919'], COMMON[NARRATIVE['t_adc020e057891919']])
    r.subsection(NARRATIVE['t_2405f9b826905b6f'], COMMON[NARRATIVE['t_2405f9b826905b6f']])
    r.p(NARRATIVE['t_e554ec4814b5ebac'])
    r.diagram('resistance-logarithmic-division', 4.2)
    r.figure('resistance-refinement.png', NARRATIVE['t_82043e636ca1bad6'], NARRATIVE['t_c8cc5c4422e1ee1f'], NARRATIVE['t_d46e276569e66bf9'], new=True, max_height=7.7)
    r.subsection(NARRATIVE['t_bcf99429da4f6f54'], COMMON[NARRATIVE['t_f04c10ae01b11f43']])
    r.figure('training-overview.png', NARRATIVE['t_e367db4a70e36530'], NARRATIVE['t_d7a18d407a263e49'], NARRATIVE['t_ce773c20f773d062'], new=True, max_height=5.4)
    r.subsection(NARRATIVE['t_b05fd0aaf8fe248b'], COMMON[NARRATIVE['t_e41cdcf07a811d78']])
    r.p(NARRATIVE['t_282cb0594b8d88b9'])
    r.equation([sub('a', 'p'), ' = max ', sub('q', 'p'), '(t),   0 ≤ t ≤ T;   θ = ', ['fraction', ['row', sub('a', NARRATIVE['t_7592b7ec4eba966a']), ' + ', sub('a', NARRATIVE['t_754309a41e0df98a'])], '2']])
    r.p(NARRATIVE['t_7df4ad7f8776ae82'])

def measured(r):
    r.h(NARRATIVE['t_2f7d1dd323b02169'])
    if r.topology == 'Branch':
        r.p(NARRATIVE['t_fcceff535cc382ea'])
    r.text(MEASURED[NARRATIVE['t_4eaea7f8f1529c60']], {1: 4})
    r.subsection(NARRATIVE['t_5a76eaa4420b95cf'], MEASURED[NARRATIVE['t_1a323d09dc36ad7e']], {1: 4})
    r.figure('n0-measured-search.png', NARRATIVE['t_6430cfb78f791167'], NARRATIVE['t_db3087c94e616dbe'], NARRATIVE['t_34544639d5948697'], 4, max_height=5.4)
    r.subsection(NARRATIVE['t_9696e6d812051bd6'], MEASURED[NARRATIVE['t_ee3ceb95ba0d5baf']])
    r.figure('n1-measured-search.png', NARRATIVE['t_71d0d99a23b91df4'], NARRATIVE['t_cc1749205043bb93'], NARRATIVE['t_29c818c0ff5c0912'], 4, max_height=5.4)

def current_classic(r):
    r.h(NARRATIVE['t_f9931b2b3294099d'])
    for key in [NARRATIVE['t_c49a3afdcd6a87df'], NARRATIVE['t_c7b6b107fec8ac88'], NARRATIVE['t_39c780750a39521d']]:
        r.subsection(key, CLASSIC[key], {1: 6, 2: 7, 3: 8})
    r.h(NARRATIVE['t_ff53b866b339f2f3'])
    r.p(NARRATIVE['t_6363a715ca12b575'])
    r.p(NARRATIVE['t_ba2647481b2e3d42'])
    r.h(NARRATIVE['t_f40fdd5fec988d91'])
    r.p(NARRATIVE['t_e9d7553f62b07602'])
    r.table(NARRATIVE['t_3020d32b3b8fc4fb'], [NARRATIVE['t_8291f1d8be2392c9'], NARRATIVE['t_8adacec63cb63f9c'], NARRATIVE['t_647ee2daca6b9b02'], NARRATIVE['t_379d6174fd5ee268'], NARRATIVE['t_a992c0e00db978c2']], [[NARRATIVE['t_dc1106194175c3d1'], '11', '1', '0', '7'], [NARRATIVE['t_72c0a0baa93c4b4a'], '3', '1', '1', '6'], [NARRATIVE['t_156454f32ce11d4d'], '18', NARRATIVE['t_7dfea7ced78bfbd5'], '—', '—'], [NARRATIVE['t_a3b39f177b09db6d'], '10', '1', '0', '7']], [58, 15, 31, 30, 31])
    r.p(NARRATIVE['t_fe88189e34b9f6fe'])
    r.figure('classic-short-r0-reset-0-positive-full.png', NARRATIVE['t_934b52a371ada7ca'], NARRATIVE['t_f482e23890d2c7dd'], NARRATIVE['t_835feba4753f9908'], 14, max_height=5.8)
    r.figure('classic-short-r0-preserve-4-positive-full.png', NARRATIVE['t_b0f0d4b3d3cbeb8b'], NARRATIVE['t_bbb5e3a30263fa8b'], NARRATIVE['t_2ac0a83f2e4d75c5'], 14, max_height=5.8)
    r.figure('classic-short-r0-reset-4-positive-full.png', NARRATIVE['t_ac3a38a1b6a666c6'], NARRATIVE['t_423f338f9a01932d'], NARRATIVE['t_6dd84f0170b6c6cb'], 14, max_height=5.8)
    r.figure('classic-short-r1-preserve-7-positive-full.png', NARRATIVE['t_2cad224f839e3b9f'], NARRATIVE['t_3cbc7bb210092a57'], NARRATIVE['t_43d5f9becfed2c6e'], 14, max_height=5.8)
    r.p(NARRATIVE['t_a590e6096991d78b'])

def current_branch(r):
    r.h(NARRATIVE['t_d0ec1452b83d9253'])
    for key in [NARRATIVE['t_13b16d69a995dcd8'], NARRATIVE['t_49f6a649ac5eb2ad'], NARRATIVE['t_fdd5b7291c589c78']]:
        r.subsection(key, BRANCH[key], {1: 9, 2: 10, 3: 11})
    r.h(NARRATIVE['t_b141e1f1cea1ccaf'])
    r.p(NARRATIVE['t_6a3c204d86e66533'])
    r.table(NARRATIVE['t_44ba2dc913a5feec'], [NARRATIVE['t_bb353389e42c866f'], NARRATIVE['t_e306854b3a21af97'], NARRATIVE['t_19d6170ce51c7821'], 'Nₛ'], [['1', '201', '86', '1'], ['2', '200', '8,090169943749473', '1'], ['3', '121', '8,090169943749473', '1'], [NARRATIVE['t_fa9d189e8646c269'], '1', '86', '1']], [40, 38, 57, 30])
    r.p(NARRATIVE['t_0baad909b6b09c52'])
    r.h(NARRATIVE['t_27b146aaf7d63ded'])
    r.p(NARRATIVE['t_201c3d0352f859ba'])
    r.table(NARRATIVE['t_f0151d1cc420085f'], [NARRATIVE['t_908b6d3a8368c31a'], NARRATIVE['t_18d6535441fb0c70'], 'TP', 'FP', 'FN', 'TN'], [[NARRATIVE['t_6b777638b7710cf0'], '16', '1', '0', '0', '7'], [NARRATIVE['t_3ffc23e5a23bf9ab'], '8', '1', '0', '0', '7'], [NARRATIVE['t_987a69b4b734f91e'], '1', '1', '0', '0', '7'], [NARRATIVE['t_0057c65837afa48c'], '7', '1', '1', '0', '6']], [65, 29, 18, 18, 18, 17])
    r.p(NARRATIVE['t_c3bea29d750fca9b'])
    r.figure('branch-short-r0-preserve-0-positive-full.png', NARRATIVE['t_a53c89b49644ae96'], NARRATIVE['t_c76adb1dd534476f'], NARRATIVE['t_8aa9759cd83eed95'], 15, max_height=4.7)
    r.figure('branch-short-r0-preserve-4-positive-full.png', NARRATIVE['t_db77047f52baf204'], NARRATIVE['t_bbf8d5a19d49a39f'], NARRATIVE['t_b3aee9f847fe961f'], 15, max_height=4.7)
    r.figure('branch-short-r0-reset-4-positive-full.png', NARRATIVE['t_d3b809cb7fd9993d'], NARRATIVE['t_eadf5e79b7f58a3c'], NARRATIVE['t_145a4d3b67c06ba2'], 15, max_height=4.7)

def historical(r):
    r.h(NARRATIVE['t_3e2ffe438ae5bc96'])
    r.subsection(NARRATIVE['t_b067d809dde23228'], MEASURED[NARRATIVE['t_74eb8883bc554f89']], {2: 5})
    ident = r.topology.lower() + '-n1-native-n2'
    r.figure(ident + '-TP.png', NARRATIVE['t_abd62166581d43c1'], NARRATIVE['t_f3e6bbb500ac01aa'] + r.topology + NARRATIVE['t_0882eeba1fe3e23a'], NARRATIVE['t_3135f8df10e954c2'], 5, max_height=4.2)
    r.figure(ident + '-TN.png', NARRATIVE['t_648a5c73cf75cbcc'], NARRATIVE['t_f61335a7c50b573c'], NARRATIVE['t_4182614e10f17898'], 5, max_height=4.2)
    r.h(NARRATIVE['t_9e13073e5d4c376d'], 2)
    r.p(NARRATIVE['t_fef01940b46bff87'])
    if r.topology == 'Classic':
        r.p(NARRATIVE['t_f23797454653a1cd'])
        r.figure('classic-phasea-saved6of8-TP.png', NARRATIVE['t_519d85b02846c1c1'], NARRATIVE['t_a0a2ef15829e823f'], NARRATIVE['t_387fd670e6e18044'], 5, max_height=6.7)

def implementation(r):
    r.h(NARRATIVE['t_d4bac85c21130d2a'])
    for title, body in IMPLEMENT.items():
        if title == NARRATIVE['t_59268fd8ef321071']:
            continue
        r.subsection(title, body)
        if title == NARRATIVE['t_77194f11e53559bd']:
            r.diagram('implementation-classes', 7.6)
        if title == NARRATIVE['t_e380a3aa7f364511']:
            r.diagram('probe-lifecycle', 4.3)
    r.h(NARRATIVE['t_b179d617867c5b07'], 2)
    r.table(NARRATIVE['t_ce7b5922bab0adde'], [NARRATIVE['t_8afe2961412fed2e'], NARRATIVE['t_0e1780163f2bcb58'], NARRATIVE['t_91cf1cfc98473fed']], [['Classic', NARRATIVE['t_5543b698c97a6429'], 'NNeuronTimeLearner'], ['Branch', NARRATIVE['t_1a1020ac83cb7e1e'], 'NNeuronTimeLearnerBranch'], ['Nₛ', NARRATIVE['t_db2678c224e14e46'], 'Normalization::SynapseCount'], ['Rₛ', NARRATIVE['t_1b9d063131b7a5b0'], 'Normalization::TipResistance'], ['M', NARRATIVE['t_dd656eabc2d0585e'], 'burst size'], [NARRATIVE['t_50daa511dd93cd66'], NARRATIVE['t_582a996f4a08fdc5'], 'CapturedPerInput']], [28, 66, 71])
    r.p(NARRATIVE['t_57d3de296a891d9f'])

def future(r):
    r.h(NARRATIVE['t_30a22bf86b1d7664'])
    r.p(NARRATIVE['t_47919a0aad8b6f05'])
    r.table(NARRATIVE['t_bd128652622dca29'], [NARRATIVE['t_7f67af3d6cd9d73d'], NARRATIVE['t_9372cada607f4799'], NARRATIVE['t_44b088cba55b97ab']], [[NARRATIVE['t_a40b3e5afdc72f6a'], NARRATIVE['t_1ca164f2278d0afb'], NARRATIVE['t_4c68720ac3e64a6b']], [NARRATIVE['t_8564a3e8e71320a4'], NARRATIVE['t_1a5da6156d88c3e5'], NARRATIVE['t_f40ad9d2c61fca90']], [NARRATIVE['t_5007935d84b3186c'], NARRATIVE['t_8b81f55532a95310'], NARRATIVE['t_b6be994d1d3679dd']], [NARRATIVE['t_2afe37eb8d59db3e'], NARRATIVE['t_abdfefb163503407'], NARRATIVE['t_744821019f8c93f1']]], [33, 68, 64])
    r.p(NARRATIVE['t_e645ed30a2e504d0'])
    r.p(NARRATIVE['t_5bc7bacc8d8fd063'])

def conclusion(r):
    r.layout.structural_heading(NARRATIVE['t_f4d55857c2971e73'])
    if r.topology == 'Classic':
        r.p(NARRATIVE['t_37681e6bd6d1e77e'])
        r.p(NARRATIVE['t_d93e5ceb715ffaa2'])
    else:
        r.p(NARRATIVE['t_9043cca0762de824'])
        r.p(NARRATIVE['t_2cbc7ae1815f861e'])
    r.p(NARRATIVE['t_4e599e30b2e7f7c9'])

def bibliography(r):
    r.layout.structural_heading(NARRATIVE['t_e94a92764693d947'])
    refs = BIBLIOGRAPHY
    r.p(NARRATIVE['t_9eddcd8c60072eea'])
    for text in refs:
        p = r.p(text)
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent = Mm(0)
        p.paragraph_format.space_after = Pt(8)
        p.paragraph_format.line_spacing = 1
        for run in p.runs:
            run.font.size = Pt(12)

def build(topology):
    r = Report(topology)
    r.p(r.doc.core_properties.title, 'Title')
    r.p(NARRATIVE['t_665f57bb420b3a79'], 'Subtitle')
    r.p(NARRATIVE['t_7ecfe3c39e917a64'], 'Subtitle')
    r.layout.structural_heading(NARRATIVE['t_34a79ab87f0f9548'])
    r.p(NARRATIVE['t_44f63b571aa801f1'])
    r.p(NARRATIVE['t_935f3d3fba9c2007'] + (NARRATIVE['t_7351dec8f0dbf33d'] if topology == 'Classic' else NARRATIVE['t_6d02a52a243de3e9']) + NARRATIVE['t_a44a5689ed542101'])
    r.p(NARRATIVE['t_bd71a8ae03702c21'])
    r.h(NARRATIVE['t_c4629051412aeda4'])
    r.p(NARRATIVE['t_5574c8c59c35735d'])
    r.subsection(NARRATIVE['t_b1d27e4a653731cd'], COMMON[NARRATIVE['t_f686e0215b4430a9']])
    source = CLASSIC if topology == 'Classic' else BRANCH
    first = NARRATIVE['t_ce6d428c2acdeae6'] if topology == 'Classic' else NARRATIVE['t_bc4523463c8245d1']
    r.subsection(first, source[first])
    r.diagram(topology.lower() + '-single-stream', 4.2)
    r.subsection(NARRATIVE['t_95e6ded1f6933c60'], COMMON[NARRATIVE['t_66e0bd4d8b3ed7ce']])
    r.diagram('pattern-four-pulses', 2.0)
    methods(r)
    r.h(NARRATIVE['t_313330e494b24d4d'] + (NARRATIVE['t_768ea69ec4f1351e'] if topology == 'Classic' else NARRATIVE['t_cacd27554b9b6d41']))
    keys = [NARRATIVE['t_65900a473d18b99d'], NARRATIVE['t_69c95e937f62d600'], NARRATIVE['t_6c54ed5bc8b64842']] if topology == 'Classic' else [NARRATIVE['t_27a21e4ed23cfa99'], NARRATIVE['t_d7c8392da994ca40']]
    for key in keys:
        r.subsection(key, source[key])
    measured(r)
    (current_classic if topology == 'Classic' else current_branch)(r)
    historical(r)
    future(r)
    conclusion(r)
    implementation(r)
    bibliography(r)
    return r.save()

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--recipe', required=True)
    parser.add_argument('--output')
    parser.add_argument('--archive-root')
    parser.add_argument('--inspect-only', action='store_true')
    args = parser.parse_args()
    if args.inspect_only:
        if args.output or args.archive_root:
            parser.error('--inspect-only does not build or read external figures')
        print(json.dumps(inspect_recipe(args.recipe), ensure_ascii=False, indent=2))
        return
    if not args.output or not args.archive_root:
        parser.error('--output and --archive-root required')
    recipe_path, recipe, sources, assets = load_recipe(args.recipe)
    lock = json.loads(sources['runtime_lock'].read_bytes())
    actual_runtime = dict(python=platform.python_version(), packages={name: importlib.metadata.version(name) for name in lock['packages']})
    if actual_runtime['python'] != lock['python'] or actual_runtime['packages'] != lock['packages']:
        raise ValueError('Use the recipe-pinned Codex workspace document runtime')
    recipe_path, recipe, sources, assets = prepare(args.recipe, args.output, args.archive_root)
    global ROOT, profile, manuscript, diagram_prose, COMMON, MEASURED, CLASSIC, BRANCH, IMPLEMENT, NARRATIVE, BIBLIOGRAPHY, FORMULAS
    ROOT = Path(args.output).resolve(strict=True)
    manuscript = recipe_path.parent
    profile = json.loads(sources['format_profile'].read_bytes())
    diagram_prose = json.loads(sources['diagram_prose'].read_bytes())['figures']
    NARRATIVE = json.loads(sources['narrative'].read_bytes())['text']
    BIBLIOGRAPHY = json.loads(sources['bibliography'].read_bytes())['entries']
    FORMULAS = formula_definitions()
    COMMON = md_sections('CommonMethod.ru.md')
    MEASURED = md_sections('MeasuredSearchExamples.ru.md')
    CLASSIC = md_sections('ClassicMethodAndResults.ru.md')
    BRANCH = md_sections('BranchMethodAndResults.ru.md')
    IMPLEMENT = md_sections('ImplementationAppendix.ru.md')
    reports = [build(topology) for topology in ('Classic', 'Branch')]
    manifest = dict(kind='timelearner_algorithm_docx_v6_recipe_build', schema_version=1, status='new_unreleased_draft', as_of_utc=recipe['as_of_science_utc'], recipe_sha256=digest(recipe_path), source_catalog=assets['source_catalog'], archived_pair_QA_reference=assets['archived_pair_QA_reference'], archived_pair_QA_applies_to_new_outputs=False, DOCX_built=True, render_and_visual_QA_complete=False, editorial_acceptance=False, full_scientific_acceptance=False, all_33_unconditionally_closed=False, released=False, scientific_gaps_at_archive_time=assets['scientific_gaps_at_archive_time'], actual_document_runtime=actual_runtime, workspace_bundle_version=lock['workspace_bundle_version'], generator=dict(path=str(Path(__file__).resolve()), sha256=digest(Path(__file__))), package_sources={name: dict(path=str(path), bytes=path.stat().st_size, sha256=digest(path)) for name, path in sources.items()}, standards=profile.get('standards', []), reports=reports, new_measurements=False, reproduction_scope='dated_v6_snapshot', current_scientific_summary=False)
    (ROOT / 'build-manifest.json').write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(dict(output=str(ROOT), reports=[dict(topology=r['topology'], bytes=r['bytes'], sha256=r['sha256']) for r in reports], render_and_visual_QA_complete=False, released=False), ensure_ascii=False))
if __name__ == '__main__':
    main()
