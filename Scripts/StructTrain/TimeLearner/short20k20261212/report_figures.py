"""Embed unchanged published PNGs in the scientific report after verifying both archives."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from docx.shared import Mm, Pt
from docx.enum.text import WD_ALIGN_PARAGRAPH as Align
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

ARCHIVE = '5cbbc5fc-e234-404b-939b-62ee332464f2'
FIGURES = [
    ('short20k-historical-branch-figures-20261212-a2', 'branch-rs-historical-0',
     'Ответ Branch/Rs на цель при 2000 Гц, 480 мс и 250 пФ [6]'),
    ('short20k-reference-pdf-20261212-a1', 'short20k-ref-classic-ns-c1000pf-d25',
     'Влияние удаления входных импульсов на отклик Classic/Ns при 20 000 Гц, 25 мс и 1 нФ [15]'),
    ('short20k-gallery-cal-classic-f5-20261212-a1', '001-characterisation-000',
     'Ответ Classic/Rs на цель при калибровке F5, 20 000 Гц, 25 мс и 25 пФ [20]'),
]


def verified(roots, folder, stem):
    relative = Path('runs')/folder/(stem+'.png.archive.json')
    copies = []
    for root in roots:
        meta = json.loads((root/relative).read_bytes())
        key = meta['sha256']
        if (meta['archive_id'] != ARCHIVE or meta['study_id'] != 'dendr-timelearner2' or
                meta['object'] != f'objects/sha256/{key[:2]}/{key}' or not 0 < meta['bytes'] <= 2**24):
            raise ValueError(relative)
        data = (root/meta['object']).read_bytes()
        if sha256(data).hexdigest()!=key or len(data)!=meta['bytes']:
            raise ValueError(key)
        copies.append(meta)
    if len(copies)!=2 or copies[0]!=copies[1] or roots[0].resolve()==roots[1].resolve():
        raise ValueError('archive copies')
    return BytesIO(data), dict(sidecar=relative.as_posix(),sha256=key,bytes=len(data))


def insert(doc, roots, index):
    folder, stem, caption = FIGURES[index-1]
    stream, record = verified(roots, folder, stem)
    photo = doc.add_paragraph()
    photo.paragraph_format.keep_with_next = True
    photo.add_run().add_picture(stream,width=Mm(163))
    label = doc.add_paragraph()
    for p in (photo,label):
        p.alignment = Align.CENTER
        p.paragraph_format.first_line_indent = Mm(0)
        p.paragraph_format.line_spacing = 1.0
        p.paragraph_format.keep_together = True
        p.paragraph_format.space_before = Pt(5)
    label.paragraph_format.space_after = Pt(6)
    label.add_run('Рисунок ')
    number = OxmlElement('w:fldSimple')
    number.set(qn('w:instr'), 'SEQ Figure')
    label._p.append(number)
    label.add_run(' — '+caption)
    for run in label.runs:
        run.font.size = Pt(12)
    return dict(record, number=index, caption=caption)
