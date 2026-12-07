from pathlib import Path
import os,sys,json,hashlib,zipfile,re,datetime,subprocess
from lxml import etree
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary').resolve()
sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
V=R/'Docs/StructTrain/TimeLearner/AlgorithmDescriptions/revision7'
B=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-05-revision7-authoring-a2')
T=Path(os.environ['TEMP']).resolve()
ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def card(p):return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
def put(p,d):p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode())
def tree(p):
    with zipfile.ZipFile(p)as z:return etree.fromstring(z.read('word/document.xml'))
def paragraphs(t):return [''.join(p.xpath('.//w:t/text()',namespaces=ns))for p in t.xpath('.//w:body//w:p',namespaces=ns)]
def images(p):
    with zipfile.ZipFile(p)as z:return sorted(hashlib.sha256(z.read(n)).hexdigest()for n in z.namelist()if n.startswith('word/media/'))
manual=dict(Branch=[3,41,43,45,46,47,48,49,50,51,52,53,54,55,56,57,58,61,66,67])
manualpath=T/'tl-v7-r5d-directly-viewed-pages-20261205.json'
if manualpath.exists():assert json.loads(manualpath.read_bytes())==manual
else:write_json_record(manualpath,manual,output_root=T)
known=json.loads((T/'tl-v7-r5d-known-visual-hashes-20261205.json').read_bytes())
for n in manual['Branch']:
    p=B/'render-branch-r5d'/('page-'+str(n).zfill(2)+'.png')
    known[sha(p)]=dict(generation='r5d',topology='Branch',page=n,path=str(p))
oldstatuspath=V/'authoring-status-20261205.json';oldstatus=json.loads(oldstatuspath.read_bytes())
assert oldstatus['current_render_generation']=='r4a'and oldstatus['all_pages_visually_reviewed']
prior=V/'authoring-status-r4a-20261205.json'
if prior.exists():assert prior.read_bytes()==oldstatuspath.read_bytes()
else:prior.write_bytes(oldstatuspath.read_bytes())
rows=[];evidence=[];semantic=[]
for top,generation,expected_figures in [('Classic','r5c',28),('Branch','r5d',24)]:
    src=B/('draft-'+top.lower()+'-'+generation)/('TimeLearner'+top+'Algorithms.ru.docx')
    out=B/('render-'+top.lower()+'-'+generation)
    row=json.loads((out/'render-manifest.json').read_bytes());build=json.loads((src.parent/'build-manifest.json').read_bytes())
    assert row['pages']==(72 if top=='Classic' else 67)and row['inline_figures']==expected_figures
    assert card(src)==row['source_DOCX']and card(out/src.name)==row['render_copy_DOCX']and card(out/src.with_suffix('.pdf').name)==row['PDF']
    direct=[];transferred=[]
    for p in sorted(out.glob('page-*.png')):
        h=sha(p);assert h in known,p;basis=known[h];assert sha(Path(basis['path']))==h
        n=int(p.stem.split('-')[1]);is_direct=basis['path']==str(p)
        (direct if is_direct else transferred).append(n)
        evidence.append(dict(topology=top,page=n,current_image=str(p),sha256=h,visual_review_basis=basis,kind='direct_current_view'if is_direct else'byte_identical_image_previously_visually_reviewed'))
    assert len(direct)+len(transferred)==row['pages']
    row.update(all_pages_visually_reviewed=True,current_render_pages_manually_reviewed=direct,byte_identical_pages_with_prior_full_page_review=transferred,released=False)
    rows.append(row)
    old=B/('draft-'+top.lower()+'-r4a')/src.name;ot=tree(old);nt=tree(src)
    op=paragraphs(ot);np=paragraphs(nt);heading='список использованных источников'
    cut=lambda p:next(i for i,s in enumerate(p)if s.casefold()==heading)
    op=op[:cut(op)];np=np[:cut(np)];assert len(op)==len(np)
    mapping={r['source_id']:r['number']for r in build['source_references']}
    deltas=[]
    for i,(before,after)in enumerate(zip(op,np)):
        expected=re.sub(r'\[(\d+)\]',lambda m:'['+str(mapping.get(int(m.group(1)),int(m.group(1))))+']',before)
        if expected!=after:
            assert re.sub(r'(?<=\d)\.(?=\d)',',',expected)==re.sub(r'(?<=\d)\.(?=\d)',',',after),(i,before,after)
            deltas.append(dict(paragraph_index=i,before=before,after=after))
    om=lambda t:[etree.tostring(e,method='c14n')for e in t.xpath('.//m:oMath',namespaces=ns)]
    assert om(ot)==om(nt)and len(om(nt))==16
    assert images(old)==images(src)and len(images(src))==expected_figures
    for rec in build['manuscript_sources']:assert sha(Path(rec['path']))==rec['sha256']
    body=paragraphs(nt);bib=body[cut(body)+1:];bib=[x for x in bib if x]
    assert len(bib)==len(mapping)
    for entry,r in zip(bib,build['source_references']):assert entry==str(r['number'])+'. '+r['description']
    bibparas=nt.xpath('.//w:body/w:p',namespaces=ns);started=False;indents=[]
    for p in bibparas:
        text=''.join(p.xpath('.//w:t/text()',namespaces=ns))
        if text.casefold()==heading:started=True;continue
        if started and text:
            vals=p.xpath('./w:pPr/w:ind/@w:firstLine',namespaces=ns);assert vals and 708<=int(vals[0])<=710;indents.append(int(vals[0]))
    rt=tree(out/src.name)
    assert len(rt.xpath('.//m:oMath',namespaces=ns))==16 and len(rt.xpath('.//w:drawing',namespaces=ns))==expected_figures
    assert not re.search(r'\{(?:source|figure):',' '.join(paragraphs(rt)))
    instructions=' '.join(rt.xpath('.//w:instrText/text()',namespaces=ns))
    assert 'TOC 'in instructions or rt.xpath('.//w:docPartGallery[@w:val="Table of Contents"]',namespaces=ns)
    semantic.append(dict(topology=top,generation=generation,old_DOCX=card(old),new_DOCX=card(src),source_id_presentation_map=mapping,referenced_sources=len(mapping),bibliography_entries=len(bib),non_bibliography_paragraphs_compared=len(op),all_body_changes_are_reference_numbering_or_explicit_decimal_separator=True,decimal_prose_paragraphs=len(deltas),decimal_changes=deltas,source_figures_byte_identical=expected_figures,OMML_expressions_identical=16,all_actual_manuscript_hashes_match=True,bibliography_first_line_twips=indents,refreshed_copy_retains_TOC_and_equations=True,old_scientific_data_not_changed=True,released=False))
result=dict(kind='timelearner_v7_bibliography_semantic_validation',schema_version=1,generations=dict(Classic='r5c',Branch='r5d'),topologies=semantic,source_marker_migration_preserves_all_non_citation_manuscript_text=True,all_source_groups_resolve_to_exact_catalogue_locators=True,all_numeric_values_identical_after_decimal_separator_change=True,render_and_visual_review_pending=False,released=False)
put(V/'BibliographySemanticValidation-20261205.json',result)
status=dict(oldstatus)
status.update(UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),current_render_generation='Classic-r5c_Branch-r5d',topologies=rows,visual_page_evidence=evidence,current_visual_review_count=len(evidence),current_total_pages=sum(r['pages']for r in rows),all_pages_visually_reviewed=True,formal_bibliographic_review_complete=True,whole_document_content_review_complete=False,full_GOST_acceptance=False,source_assets_archived=False,released=False,new_measurements=False,whole_plan_complete=False,previous_visual_record='authoring-status-r4a-20261205.json',semantic_comparison='BibliographySemanticValidation-20261205.json',bibliography_review='BibliographyReview-20261205.json',decimal_prose_review=['DecimalProseCorrection-20261205.json','DecimalHeadingCorrection-20261205.json'])
status['resolved_source_clarifications']=oldstatus['resolved_source_clarifications']+['BIBLIO-ORDER-010: immutable source IDs, per-document first-use numbering, formal descriptions and 31 exact Git locators','DECIMAL-PROSE-011: Russian prose and six Branch headings use comma; all numerical data, OMML and 52 figure bytes unchanged']
assert len(evidence)==139
write_json_record(V/'authoring-status-r5cd-20261205.json',status,output_root=V.resolve())
put(oldstatuspath,status)
review=json.loads((V/'BibliographyReview-20261205.json').read_bytes());review.update(document_build_and_visual_acceptance_pending=False,all139_pages_have_verified_visual_review=True,semantic_validation='BibliographySemanticValidation-20261205.json',visual_review='authoring-status-r5cd-20261205.json',whole_scientific_content_acceptance=False,released=False);put(V/'BibliographyReview-20261205.json',review)
editionpath=V/'edition-inputs.json';edition=json.loads(editionpath.read_bytes());edition.update(format_profile='gost-profile-20261205.json',status='bibliography_and_all_pages_reviewed_20261205_not_released',latest_authoring_record='authoring-status-20261205.json',formal_bibliographic_review_complete=True)
edition['still_required']=[s for s in edition['still_required']if s not in ['Generate all required original and additional response pages','Render and inspect every page of both DOCX files']]
put(editionpath,edition)
print(json.dumps(dict(pages=len(evidence),topologies=[dict(topology=r['topology'],pages=r['pages'],direct=len(r['current_render_pages_manually_reviewed']))for r in rows],formulae_identical=32,figures_identical=52,scientific_acceptance=False,released=False)))
