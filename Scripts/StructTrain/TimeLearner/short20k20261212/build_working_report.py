"""Native editable DOCX draft; final page/render acceptance remains separate."""
import sys,re,json,hashlib
from pathlib import Path
from docx import Document
from docx.shared import Mm,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from report_figures import insert, FIGURES
final='--final' in sys.argv
source,out,primary,replica=map(Path,[v for v in sys.argv[1:] if v!='--final'])
out.mkdir(exist_ok=False)
figures=[]
doc=Document();section=doc.sections[0];section.page_width=Mm(210);section.page_height=Mm(297);section.left_margin=Mm(30);section.right_margin=Mm(15);section.top_margin=section.bottom_margin=Mm(20);section.different_first_page_header_footer=True
for name in ('Normal','Title','Heading 1','Heading 2','Caption','Footer'):
 style=doc.styles[name];style.font.name='Times New Roman';style.font.size=Pt(14);style.font.color.rgb=RGBColor(0,0,0)
 fonts=style.element.get_or_add_rPr().get_or_add_rFonts()
 for attr in ('asciiTheme','hAnsiTheme','eastAsiaTheme','cstheme'):
  if qn('w:'+attr) in fonts.attrib:del fonts.attrib[qn('w:'+attr)]
 for attr in ('ascii','hAnsi','eastAsia','cs'):fonts.set(qn('w:'+attr),'Times New Roman')
 for border in style.element.xpath('./w:pPr/w:pBdr'):border.getparent().remove(border)
 style.paragraph_format.line_spacing=1.5;style.paragraph_format.space_after=Pt(0)
normal=doc.styles['Normal'].paragraph_format;normal.first_line_indent=Mm(12.5);normal.alignment=WD_ALIGN_PARAGRAPH.JUSTIFY
doc.styles['Heading 1'].paragraph_format.page_break_before=True;doc.styles['Heading 1'].paragraph_format.first_line_indent=Mm(0);doc.styles['Heading 1'].paragraph_format.keep_with_next=True
if final:
 doc.styles['Title'].font.size=Pt(18);doc.styles['Title'].font.bold=True
 doc.styles['Title'].paragraph_format.space_before=Pt(150)
 doc.styles['Title'].paragraph_format.space_after=Pt(48)
 doc.styles['Title'].paragraph_format.first_line_indent=Mm(0)
title=doc.add_paragraph('ДЕНДРИТНОЕ ОБУЧЕНИЕ\nКороткое исследование и сопоставление результатов',style='Title');title.alignment=WD_ALIGN_PARAGRAPH.CENTER
doc.add_paragraph('Итоговый научный отчёт по измерениям при 2000 и 20 000 Гц' if final else 'Рабочая редакция от 12 декабря 2026 года. Научная серия продолжается. Итоговое заключение и приёмка страниц не выполнены.').alignment=WD_ALIGN_PARAGRAPH.CENTER
doc.add_paragraph('13 декабря 2026 года. Выпуск 1' if final else 'Общий срок исследования: 14 декабря 2026 года, 11:22:51 МСК.').alignment=WD_ALIGN_PARAGRAPH.CENTER
if final:
 for para in doc.paragraphs:para.paragraph_format.first_line_indent=Mm(0)
 doc.paragraphs[-1].paragraph_format.space_before=Pt(150)
else:doc.add_paragraph('2026').alignment=WD_ALIGN_PARAGRAPH.CENTER
footer=section.footer.paragraphs[0];footer.alignment=WD_ALIGN_PARAGRAPH.CENTER;field=OxmlElement('w:fldSimple');field.set(qn('w:instr'),'PAGE');footer._p.append(field)
lines=source.read_text(encoding='utf-8-sig').splitlines();i=next(j for j,line in enumerate(lines) if line.startswith('## '))
while i<len(lines):
 line=lines[i].strip()
 if not line:i+=1;continue
 if line.startswith('## '):doc.add_paragraph(line[3:],style='Heading 1');i+=1;continue
 if line.startswith('|'):
  rows=[]
  while i<len(lines) and lines[i].strip().startswith('|'):
   cells=[s.strip() for s in lines[i].strip().strip('|').split('|')]
   if not all(re.fullmatch(r':?-+:?',c) for c in cells):rows.append(cells)
   i+=1
  table=doc.add_table(rows=0,cols=len(rows[0]));table.autofit=False;widths={5:[35,23,27,22,58],3:[38,46,81]}[len(rows[0])]
  borders=OxmlElement('w:tblBorders')
  for edge in ('top','bottom','insideH'):
   border=OxmlElement('w:'+edge)
   for key,value in [('val','single'),('sz','6' if edge!='insideH' else '4'),('color','000000' if edge!='insideH' else '999999')]:border.set(qn('w:'+key),value)
   borders.append(border)
  table._tbl.tblPr.append(borders)
  if any(len(row)!=len(widths) for row in rows):raise ValueError('inconsistent table columns')
  for column,width in zip(table.columns,widths):column.width=Mm(width)
  for index,values in enumerate(rows):
   row=table.add_row();cells=row.cells
   row._tr.get_or_add_trPr().append(OxmlElement('w:cantSplit'))
   for col,(cell,value) in enumerate(zip(cells,values)):
    cell.width=Mm(widths[col]);cell.text='—' if value=='не определено' else value
    for p in cell.paragraphs:
     p.paragraph_format.first_line_indent=Mm(0);p.paragraph_format.line_spacing=1.0;p.paragraph_format.space_before=Pt(3);p.paragraph_format.space_after=Pt(3);p.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.LEFT
     for run in p.runs:run.font.size=Pt(12);run.bold=index==0
   if index==0:repeat=OxmlElement('w:tblHeader');table.rows[index]._tr.get_or_add_trPr().append(repeat)
  continue
 paragraph=[line];i+=1
 while i<len(lines) and lines[i].strip() and not lines[i].startswith(('## ','|')) and not re.match(r'^\d+\. ',lines[i]):paragraph.append(lines[i].strip());i+=1
 text=' '.join(paragraph);p=doc.add_paragraph(text)
 if re.match(r'^\d+\. ',text):p.paragraph_format.alignment=WD_ALIGN_PARAGRAPH.LEFT;p.paragraph_format.keep_together=True;p.paragraph_format.first_line_indent=Mm(0);p.paragraph_format.line_spacing=1.15;p.paragraph_format.space_after=Pt(5)
 if text.startswith('Таблица '):p.paragraph_format.first_line_indent=Mm(0);p.paragraph_format.keep_with_next=True
 match=re.search(r'На рисунке (\d+) ',text)
 if match:
  p.paragraph_format.keep_with_next=True
  number=int(match.group(1))
  if number!=len(figures)+1:raise ValueError('figure order')
  figures.append(insert(doc,(primary,replica),number))
if len(figures)!=len(FIGURES):raise ValueError('missing figures')
doc.core_properties.title='Дендритное обучение: короткое исследование';doc.core_properties.subject='Итоговый отчёт, выпуск 1' if final else 'Рабочая редакция; не окончательный отчёт';doc.core_properties.author=''
target=out/'DendrTimeLearner2-ShortResearch-20261213-v1.docx' if final else out/'DendrTimeLearner2-ShortResearch-working-20261212.docx';doc.save(target)
manifest=dict(kind='short20k_final_build' if final else 'dendr_timelearner2_working_report_build',source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),output_sha256=hashlib.sha256(target.read_bytes()).hexdigest(),output=str(target),python=sys.executable,native_paragraphs=len(doc.paragraphs),native_tables=len(doc.tables),layout_profile='gost-next-edition-profile.json; A4 30/15/20/20 mm TNR14 1.5',final_report=final,rendered=False,every_page_reviewed=False,figures_embedded=True,figures=figures,remaining='Render and review pages' if final else 'Close scientific runs, complete results and sources, verify fields and render every page.')
(out/'build.json').write_text(json.dumps(manifest,indent=2)+'\n');print(json.dumps(manifest))
