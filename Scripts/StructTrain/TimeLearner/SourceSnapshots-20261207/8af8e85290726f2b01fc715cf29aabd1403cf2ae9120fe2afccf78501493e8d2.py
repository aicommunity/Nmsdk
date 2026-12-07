from pathlib import Path
import argparse,datetime,hashlib,json,os
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');V=R/'Docs/StructTrain/TimeLearner/AlgorithmDescriptions/revision7';B=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-05-revision7-authoring-a2');T=Path(os.environ['TEMP'])
p=argparse.ArgumentParser();p.add_argument('--topology',choices=['Classic','Branch']);p.add_argument('--pages',nargs='*',type=int);a=p.parse_args()
log=B/'visual-QA-pairs-r3/manually-viewed-pages.json'
if log.exists():manual=json.loads(log.read_bytes())
else:manual={'Classic':[8,9,10,11,16,17,68,69],'Branch':[]}
if a.topology:manual[a.topology]=sorted(set(manual[a.topology])|set(a.pages or[]))
log.write_text(json.dumps(manual,indent=2)+'\n','utf8')
old=json.loads((V/'authoring-status-20261205.json').read_bytes())
if 'current_render_generation'in old and old['current_render_generation']=='r3':old=json.loads((V/'authoring-status-r2-20261205.json').read_bytes())
else:
 target=V/'authoring-status-r2-20261205.json'
 if not target.exists():target.write_bytes((json.dumps(old,ensure_ascii=False,indent=2)+'\n').encode())
known={}
def known_page(topology,generation,page):
 f=B/('render-'+topology.lower()+'-'+generation)/('page-'+str(page).zfill(2)+'.png');h=hashlib.sha256(f.read_bytes()).hexdigest()
 known.setdefault(h,dict(topology=topology,generation=generation,page=page,path=str(f),sha256=h))
for top in old['topologies']:
 pages=set(top['current_render_pages_manually_reviewed'])
 pages|=set(range(14,22))|{48,49,68,69} if top['topology']=='Classic' else {52,53,62,63}
 for page in sorted(pages):known_page(top['topology'],'r2',page)
for name,pages in manual.items():
 for page in pages:known_page(name,'r3',page)
rows=json.loads((T/'tl-v7-new-r3-render-20261205.json').read_bytes());evidence=[]
for row in rows:
 name=row['topology'];verified=[];missing=[]
 for page in range(1,row['pages']+1):
  f=B/('render-'+name.lower()+'-r3')/('page-'+str(page).zfill(2)+'.png');h=hashlib.sha256(f.read_bytes()).hexdigest()
  if h in known:
   verified.append(page);evidence.append(dict(topology=name,page=page,current_image=str(f),sha256=h,visual_review_basis=known[h],kind='direct_current_view'if page in manual[name]else'byte_identical_image_previously_visually_reviewed'))
  else:missing.append(page)
 row.update(current_render_pages_manually_reviewed=manual[name],current_render_pages_visually_reviewed=verified,remaining_pages_to_review=missing,all_pages_visually_reviewed=not missing,released=False)
status=dict(kind='timelearner_algorithm_v7_authoring_status',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),current_render_generation='r3',DOCX_built=True,fields_refreshed=True,topologies=rows,visual_page_evidence=evidence,current_visual_review_count=len(evidence),current_total_pages=sum(r['pages']for r in rows),byte_identical_review_transfer_scope='Exact full PNG SHA256 equality only; no inferred textual/layout similarity.',resolved_source_clarifications=['NOTATION-INDEX-001: report i=1..M, r=M, explicit code-index mapping in implementation table','NOTATION-TOL-002: both tolerances defined before first objective inequality, native inline OMML','NOTATION-FIG2-003: all topology symbols defined before their first figure','DIAGRAM-TICK-004: repeated scheduler/sample arrows stated in figure prose','GOST-TABLE-005: compact tables kept on one page, header centered, body left aligned'],all_pages_visually_reviewed=all(r['all_pages_visually_reviewed']for r in rows),whole_document_content_review_complete=False,full_GOST_acceptance=False,source_assets_archived=False,released=False,new_measurements=False,whole_plan_complete=False)
(V/'authoring-status-20261205.json').write_bytes((json.dumps(status,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(dict(reviewed=len(evidence),total=status['current_total_pages'],remaining={r['topology']:r['remaining_pages_to_review']for r in rows},released=False)))
