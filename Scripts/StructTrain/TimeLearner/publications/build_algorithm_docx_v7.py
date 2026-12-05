"""Build the maintained algorithm reports from explicit text and verified figures.

No measurements, models or missing figures are synthesized. A build remains an
unreleased draft until its scientific content and every rendered page are reviewed.
The dated v6 generator, recipes and issued documents are unaffected.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.metadata
import json
import platform
import re
import sys

REPOSITORY=Path(__file__).resolve().parents[4]
if __package__ in (None,''):sys.path.insert(0,str(REPOSITORY))

from docx import Document
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Mm,Pt
from PIL import Image

from Scripts.StructTrain.TimeLearner.publications.gost_layout import GostDraftLayout
from Scripts.StructTrain.TimeLearner.publications.word_math import inline_math,sub


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def load(path):return json.loads(Path(path).read_bytes())
def require(value,reason):
    if not value:raise ValueError(reason)


def figure_bookmark(ident):
    return 'fig_'+ident.replace('-','_')[:24]+'_'+hashlib.sha256(ident.encode()).hexdigest()[:8]


def verified_file(root,record):
    require(type(record) is dict and set(record) in ({'path','bytes','sha256'},
            {'path','bytes','sha256','text_newlines'}),'report_file_record')
    relative=Path(record['path'])
    require(not relative.is_absolute() and '..' not in relative.parts,'report_relative_path')
    path=root/relative
    require(path.is_file() and path.resolve(strict=True).is_relative_to(root.resolve(strict=True)),'report_input_scope:'+str(path))
    raw=path.read_bytes()
    if 'text_newlines'in record:
        require(record['text_newlines']=='LF','report_known_text_normalization')
        raw=raw.decode('utf8').replace('\r\n','\n').encode('utf8')
        require(b'\r'not in raw,'report_standalone_CR')
    require(len(raw)==record['bytes'] and hashlib.sha256(raw).hexdigest()==record['sha256'],'report_input_changed:'+str(path))
    return path


def field(paragraph,instruction,value):
    node=OxmlElement('w:fldSimple');node.set(qn('w:instr'),instruction)
    run=OxmlElement('w:r');text=OxmlElement('w:t');text.text=str(value)
    run.append(text);node.append(run);paragraph._p.append(node)
    return node


def toc_field(paragraph):
    # A TOC spans paragraphs after refresh; it must be a complex Word field.
    # A simple field was ignored by the actual LibreOffice index importer.
    for kind in ('begin','instruction','separate','end'):
        run=paragraph.add_run()
        if kind=='instruction':
            node=OxmlElement('w:instrText');node.set(qn('xml:space'),'preserve')
            node.text=' TOC \\o "1-2" \\h \\z \\u '
        else:
            node=OxmlElement('w:fldChar');node.set(qn('w:fldCharType'),kind)
            if kind=='begin':node.set(qn('w:dirty'),'true')
        run._r.append(node)


class Report:
    def __init__(self,recipe,profile,figures,asset_root,formulas):
        self.recipe=recipe;self.figures=figures;self.asset_root=asset_root;self.formulas=formulas
        self.doc=Document();self.doc.styles.add_style('Псевдокод',1)
        self.layout=GostDraftLayout(self.doc,profile)
        self.doc.styles['Normal'].paragraph_format.widow_control=True
        for name in ['Caption','Subtitle']:
            self.doc.styles[name].font.size=Pt(12)
        self.doc.styles['Title'].font.size=Pt(16);self.doc.styles['Title'].font.bold=True
        self.doc.core_properties.title=recipe['title'];self.doc.core_properties.subject=recipe['subject']
        self.doc.core_properties.author='';self.doc.core_properties.last_modified_by=''
        update=OxmlElement('w:updateFields');update.set(qn('w:val'),'true');self.doc.settings.element.append(update)
        self.figure_numbers={};self.figure_records=[];self.bookmark_id=0
        # Source IDs describe immutable data groups. Presentation numbers follow
        # first appearance independently in the Classic and Branch documents.
        self.source_numbers={}

    def citation(self,source_id):
        require(type(source_id)is int and 1<=source_id<=len(self.recipe['bibliography']),
                'report_unknown_source:'+str(source_id))
        if source_id not in self.source_numbers:
            self.source_numbers[source_id]=len(self.source_numbers)+1
        return '['+str(self.source_numbers[source_id])+']'

    def cited_text(self,text):
        # Explicit markers keep scientific array literals such as [1] intact.
        return re.sub(r'\{source:(\d+)\}',lambda m:self.citation(int(m.group(1))),text)

    def paragraph(self,text,style=None):
        p=self.doc.add_paragraph(style=style)
        for part in re.split(r'(\{figure:[a-z0-9_-]+\}|\{source:\d+\}|εₜ|ε_A,i)',text):
            if part.startswith('{figure:'):
                ident=part[8:-1];require(ident in self.figure_numbers,'report_forward_figure_reference:'+ident)
                field(p,' REF '+figure_bookmark(ident)+' \\h ',self.figure_numbers[ident])
            elif part.startswith('{source:'):p.add_run(self.citation(int(part[8:-1])))
            elif part=='εₜ':inline_math(p,sub('ε','t'))
            elif part=='ε_A,i':inline_math(p,sub('ε','A,i'))
            elif part:
                text=part.replace('`','')
                if 't₁, …, tₘ'in text:
                    before,after=text.split('t₁, …, tₘ',1);p.add_run(before)
                    inline_math(p,sub('t','1'),', …, ',sub('t','M'));p.add_run(after)
                else:p.add_run(text)
        return p

    def equation(self,ident):
        require(ident in self.formulas,'report_unknown_equation:'+ident)
        p=self.doc.add_paragraph();inline_math(p,*self.formulas[ident])
        self.layout.number_equation(p);p.paragraph_format.keep_together=True
        p.runs[-1].clear();p.add_run('\t(');field(p,' SEQ Equation \\* ARABIC ',self.layout.equations);p.add_run(')')

    def table(self,rows):
        require(len(rows)>=2 and len(rows[0])>=2 and all(len(r)==len(rows[0])for r in rows),'report_table_shape')
        t=self.doc.add_table(rows=1,cols=len(rows[0]));t.autofit=False
        width=165/len(rows[0])
        for column in t.columns:column.width=Mm(width)
        for c,text in zip(t.rows[0].cells,rows[0]):c.text=self.cited_text(text)
        t.rows[0]._tr.get_or_add_trPr().append(OxmlElement('w:tblHeader'))
        for values in rows[1:]:
            for c,text in zip(t.add_row().cells,values):c.text=self.cited_text(text)
        self.layout.format_table(t)
        # All tables in the current reports are compact. Move the entire table
        # when it does not fit, rather than producing an unlabelled continuation
        # (GOST 7.32-2017, 6.6.3). Larger future tables still need explicit review.
        compact=len(rows)<=12 and sum(len(value)for row in rows for value in row)<=2000
        for index,row in enumerate(t.rows):
            row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
            for cell in row.cells:
                for p in cell.paragraphs:
                    p.paragraph_format.keep_with_next=index==0 or (compact and index<len(rows)-1)
                    p.alignment=WD_ALIGN_PARAGRAPH.CENTER if index==0 else WD_ALIGN_PARAGRAPH.LEFT
                    p.paragraph_format.space_before=p.paragraph_format.space_after=Pt(2)
        borders=OxmlElement('w:tblBorders')
        for name in ['top','left','bottom','right','insideH','insideV']:
            node=OxmlElement('w:'+name);node.set(qn('w:val'),'single');node.set(qn('w:sz'),'4')
            node.set(qn('w:color'),'D9D9D9');borders.append(node)
        t._tbl.tblPr.append(borders)

    def figure(self,ident):
        require(ident in self.figures and ident not in self.figure_numbers,'report_unknown_or_duplicate_figure:'+ident)
        spec=self.figures[ident];path=verified_file(self.asset_root,spec['file'])
        number=len(self.figure_numbers)+1;self.figure_numbers[ident]=number
        p=self.paragraph(spec['before']);p.paragraph_format.keep_with_next=True
        with Image.open(path)as im:width,height=im.size
        scale=min(165/width,spec.get('maximum_height_mm',175)/height)
        p=self.paragraph('');p.alignment=WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.first_line_indent=Mm(0);p.paragraph_format.keep_with_next=True
        pic=p.add_run().add_picture(str(path),width=Mm(width*scale),height=Mm(height*scale))
        pic._inline.docPr.set('descr',spec['caption'])
        p=self.paragraph('Рисунок ','Caption');self.bookmark_id+=1
        start=OxmlElement('w:bookmarkStart');start.set(qn('w:id'),str(self.bookmark_id));start.set(qn('w:name'),figure_bookmark(ident))
        end=OxmlElement('w:bookmarkEnd');end.set(qn('w:id'),str(self.bookmark_id))
        p._p.append(start);field(p,' SEQ Figure \\* ARABIC ',number);p._p.append(end)
        p.add_run(' — '+spec['caption']);p.paragraph_format.keep_with_next=spec.get('source')is not None
        p.paragraph_format.keep_together=True
        if spec.get('source')is not None:
            require(type(spec['source'])is int and 1<=spec['source']<=len(self.recipe['bibliography']),'report_figure_source')
            self.paragraph('Источник измерений '+self.citation(spec['source']),'Caption')
        self.paragraph(spec['after'])
        self.figure_records.append(dict(id=ident,number=number,source=spec.get('source'),
            source_reference_number=self.source_numbers.get(spec.get('source')),**spec['file']))

    def manuscript(self,path):
        lines=path.read_text('utf8').splitlines();i=0;pending=[]
        def flush():
            if pending:self.paragraph(' '.join(pending));pending.clear()
        while i<len(lines):
            line=lines[i].strip()
            if not line:flush();i+=1;continue
            if line.startswith('# '):flush();i+=1;continue
            if line.startswith('## '):flush();self.layout.heading(line[3:],2);i+=1;continue
            if line.startswith(':::equation '):flush();self.equation(line.split()[1]);i+=1;continue
            if line.startswith(':::figure '):flush();self.figure(line.split()[1]);i+=1;continue
            if line.startswith('Таблица — '):flush();self.layout.table_caption(line.split('—',1)[1].strip());i+=1;continue
            if line.startswith('|'):
                flush();rows=[]
                while i<len(lines)and lines[i].strip().startswith('|'):
                    row=[c.strip()for c in lines[i].strip().strip('|').split('|')]
                    if not all(re.fullmatch(r':?-+:?',c)for c in row):rows.append(row)
                    i+=1
                self.table(rows);continue
            if line.startswith('```'):
                require(line=='```text','report_only_plain_pseudocode_fences');flush();i+=1;code=[]
                while i<len(lines)and lines[i].strip()!='```':code.append(lines[i]);i+=1
                require(i<len(lines),'report_unclosed_code');p=self.paragraph('\n'.join(code),'Псевдокод')
                p.paragraph_format.keep_together=True;i+=1;continue
            require(not line.startswith(':::')and not line.startswith('###'),'report_unknown_manuscript_directive')
            pending.append(line);i+=1
        flush()


def context(recipe_path,asset_root=None):
    path=Path(recipe_path).resolve(strict=True);recipe=load(path);root=REPOSITORY.resolve(strict=True)
    require(recipe['kind']=='timelearner_algorithm_docx_v7_recipe'and type(recipe['schema_version'])is int and
            recipe['schema_version']==1 and recipe['topology']in ('Classic','Branch')and
            type(recipe.get('chapters'))is list and recipe['chapters']and
            type(recipe.get('bibliography'))is list and recipe['bibliography'],'report_recipe_schema')
    require(recipe.get('citation_syntax')=='source_tokens_v1','report_explicit_source_markers_required')
    catalogue=load(verified_file(root,recipe['bibliography_catalogue']))
    require(catalogue['kind']=='timelearner_algorithm_reports_bibliographic_source_catalogue'and
            [v['source_id']for v in catalogue['source_groups']]==list(range(1,len(recipe['bibliography'])+1)),
            'report_source_catalogue_schema')
    profile=load(verified_file(root,recipe['format_profile']))
    runtime_lock=load(verified_file(root,recipe['runtime_lock']))
    actual=dict(python=platform.python_version(),packages={n:importlib.metadata.version(n)for n in runtime_lock['packages']})
    require(actual['python']==runtime_lock['python'] and actual['packages']==runtime_lock['packages'],'report_pinned_document_runtime_required')
    formulas=load(verified_file(root,recipe['formulas']))['equations']
    figures=load(verified_file(root,recipe['figures']))['figures']
    chapters=[(c['title'],verified_file(root,c['file']),c.get('structural',False))for c in recipe['chapters']]
    for spec in figures.values():
        require(all(type(spec.get(k))is str and spec[k].strip()for k in ('before','caption','after')),'report_figure_explanation')
        if asset_root is not None:verified_file(Path(asset_root).resolve(strict=True),spec['file'])
    return path,recipe,profile,formulas,figures,chapters


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--recipe',required=True)
    parser.add_argument('--asset-root');parser.add_argument('--output');parser.add_argument('--inspect-only',action='store_true')
    args=parser.parse_args(argv)
    path,recipe,profile,formulas,figures,chapters=context(args.recipe,args.asset_root)
    if args.inspect_only:
        require(args.output is None,'report_inspect_has_no_output')
        print(json.dumps(dict(topology=recipe['topology'],chapters=len(chapters),equations=len(formulas),
            figures=len(figures),assets_verified=args.asset_root is not None,released=False),ensure_ascii=False));return
    require(args.asset_root and args.output,'report_asset_root_and_output_required')
    output=Path(args.output).resolve(strict=False)
    require(not output.exists() and not output.is_relative_to(REPOSITORY.resolve(strict=True)),'report_fresh_external_output_required')
    require(not any((p/'.git').exists()for p in output.parents),'report_git_output_forbidden')
    r=Report(recipe,profile,figures,Path(args.asset_root).resolve(strict=True),formulas)
    r.paragraph('Проект Nmsdk','Subtitle');r.paragraph(recipe['title'],'Title');r.paragraph(recipe['subject'],'Subtitle')
    r.paragraph(recipe['science_as_of'],'Subtitle');r.paragraph('2026','Subtitle')
    heading=r.layout.structural_heading('Содержание')
    outline=OxmlElement('w:outlineLvl');outline.set(qn('w:val'),'9');heading._p.get_or_add_pPr().append(outline)
    toc_field(r.paragraph(''))
    for title,source,structural in chapters:
        (r.layout.structural_heading if structural else r.layout.heading)(title);r.manuscript(source)
    r.layout.structural_heading('Список использованных источников')
    for source_id,number in r.source_numbers.items():
        entry=recipe['bibliography'][source_id-1]
        p=r.paragraph(str(number)+'. '+entry);p.alignment=WD_ALIGN_PARAGRAPH.LEFT
        p.paragraph_format.first_line_indent=Mm(profile['body']['first_line_indent_mm'])
        p.paragraph_format.space_after=Pt(6)
    output.mkdir(parents=True);docx=output/('TimeLearner'+recipe['topology']+'Algorithms.ru.docx');r.doc.save(docx)
    result=dict(kind='timelearner_algorithm_docx_v7_build',schema_version=1,topology=recipe['topology'],
        recipe=dict(path=str(path),sha256=sha(path)),output=dict(path=str(docx),bytes=docx.stat().st_size,sha256=sha(docx)),
        generator=dict(path=str(Path(__file__).resolve()),sha256=sha(__file__)),
        manuscript_sources=[dict(title=t,path=str(p),sha256=sha(p),structural=s)for t,p,s in chapters],
        actual_runtime=dict(python=platform.python_version(),packages={n:importlib.metadata.version(n)for n in ['python-docx','Pillow']}),
        figures=r.figure_records,equations=r.layout.equations,tables=r.layout.tables,standards=profile['standards'],
        bibliography_catalogue=recipe['bibliography_catalogue'],
        source_references=[dict(source_id=k,number=n,description=recipe['bibliography'][k-1])
                           for k,n in r.source_numbers.items()],
        DOCX_built=True,fields_refreshed=False,render_and_all_page_visual_QA_complete=False,
        scientific_acceptance=False,editorial_acceptance=False,released=False,new_measurements=False,
        remaining_scientific_work=recipe['remaining_scientific_work'])
    (output/'build-manifest.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
    print(json.dumps(dict(output=str(docx),figures=len(r.figure_records),equations=r.layout.equations,released=False),ensure_ascii=False))


if __name__=='__main__':main()
