from pathlib import Path
import json,sys,os,hashlib,zipfile,datetime
from lxml import etree
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');V=R/'Docs/StructTrain/TimeLearner/AlgorithmDescriptions/revision7';T=Path(os.environ['TEMP']).resolve()
sys.path[:0]=[str(R),str(T)]
from tl_v7_final_page_QA_20261205 import build
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
qa=build();assert qa['all_pages_visually_reviewed'] and qa['credited_pages']==qa['total_pages']==148
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def card(p):p=Path(p);return dict(path=str(p),bytes=p.stat().st_size,sha256=sha(p))
checked=[]
for z in qa['topologies']:
    m=z['manifest'];p=Path(m['render_copy_DOCX']['path'])
    with zipfile.ZipFile(p)as archive:
        tree=etree.fromstring(archive.read('word/document.xml'));styles=etree.fromstring(archive.read('word/styles.xml'));footers=[archive.read(n)for n in archive.namelist()if n.startswith('word/footer')and n.endswith('.xml')]
    normal=styles.find("w:style[@w:styleId='Normal']",NS);assert normal is not None
    font=normal.find('w:rPr/w:rFonts',NS);size=normal.find('w:rPr/w:sz',NS);spacing=normal.find('w:pPr/w:spacing',NS)
    assert font.get('{'+NS['w']+'}ascii')=='Times New Roman' and size.get('{'+NS['w']+'}val')=='28'
    assert spacing.get('{'+NS['w']+'}line')=='360'
    sections=tree.findall('.//w:sectPr',NS);section_records=[]
    for section in sections:
        pg=section.find('w:pgSz',NS);mar=section.find('w:pgMar',NS);get=lambda element,key:int(element.get('{'+NS['w']+'}'+key))
        assert abs(get(pg,'w')-11906)<=2 and abs(get(pg,'h')-16838)<=2
        assert all(abs(get(mar,k)-expected)<=2 for k,expected in [('left',1701),('right',850),('top',1134),('bottom',1134)])
        section_records.append(dict(page_twips={k:get(pg,k)for k in ['w','h']},margin_twips={k:get(mar,k)for k in ['left','right','top','bottom']}))
    instructions=' '.join(tree.xpath('.//w:instrText/text()',namespaces=NS));assert 'TOC' in instructions and any(b'PAGE' in raw for raw in footers)
    assert len(tree.findall('.//m:oMath',NS))==19 and len(tree.findall('.//w:drawing',NS))==(29 if z['topology']=='Classic' else 25)
    texts=[''.join(p.xpath('.//w:t/text()',namespaces=NS))for p in tree.findall('.//w:p',NS)]
    assert not any('{source:'in s or '{figure:'in s for s in texts)
    checked.append(dict(topology=z['topology'],DOCX=card(p),PDF=m['PDF'],pages=m['pages'],numbered_equations=15,native_OMML_expressions=19,figures=m['inline_figures'],A4_and_margins=section_records,Times_New_Roman_14pt_body=True,one_and_half_body_line_spacing=True,editable_TOC_and_PAGE_fields=True,all_pages_visually_reviewed=True,page_evidence=z['pages']))
record=dict(kind='timelearner_algorithm_v7_authoring_status',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),current_render_generation='Classic-r6e_Branch-r6e',current_total_pages=148,current_visual_review_count=148,topologies=checked,DOCX_built=True,fields_refreshed=True,all_pages_visually_reviewed=True,byte_identical_review_transfer_scope='Exact full PNG SHA256 equality only; prior accepted r5c/r5d, three actually viewed r6d pages, or an actually viewed identical r6e page.',manual_review_batches=qa['manual_batches'],scientific_text_review='MathematicalAndFamilyReview-20261205.json',scientific_text_review_complete=True,complete_scoped_historical_family_inventory=True,formal_bibliographic_review_complete=True,source_groups=9,verified_source_locators=38,source_catalogue_commit='8cfd89211ebdfaab2fb41f074057780ac9d5e6bd',GOST_layout_and_citations_accepted=True,GOST_scope='Applied scientific-description profile gost-profile-20261205.json; administrative registration of a complete institutional NIR report is not claimed or fabricated.',full_registered_NIR_report_claimed=False,source_assets_archived=False,new_measurements=False,scientific_execution_repeated=False,released=False,whole_plan_complete=False,remaining=['External publication of complete reproduction inputs, final DOCX and PDF, with verified content references.','Final requirement-to-evidence acceptance of original stages0-12 and Git integration.'])
write_json_record(V/'authoring-status-r6e-20261205.json',record,output_root=R)
(V/'authoring-status-20261205.json').write_bytes((V/'authoring-status-r6e-20261205.json').read_bytes())
p=V/'edition-inputs.json';raw=p.read_bytes();nl='\r\n'if b'\r\n'in raw else'\n';d=json.loads(raw);d.update(status='content_and_all148_pages_accepted_pending_external_publication',complete_historical_family_inventory=True,historical_family_inventory_scope='All11 qualifying examples of 20261122 registry plus final fixed matrix, grouped as geometry/Ns and geometry/Rs; PhaseA original Classic/Rs variant distinguished; optionalC not invented as a separately successful family.',final_content_review='MathematicalAndFamilyReview-20261205.json',final_authoring_review='authoring-status-r6e-20261205.json')
p.write_bytes((json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n').replace('\n',nl).encode('utf8'))
print(json.dumps(dict(documents=2,pages=148,numbered_equations_each=15,all_pages_reviewed=True,released=False)))
