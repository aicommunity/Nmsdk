from pathlib import Path
import os,json,hashlib,datetime,argparse
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');V=R/'Docs/StructTrain/TimeLearner/AlgorithmDescriptions/revision7';B=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-05-revision7-authoring-a2');Q=B/'visual-QA-pairs-r4a';Q.mkdir(exist_ok=True)
a=argparse.ArgumentParser();a.add_argument('--topology',choices=['Classic','Branch']);a.add_argument('--pages',nargs='*',type=int,default=[]);args=a.parse_args()
old=json.loads((V/'authoring-status-r3-20261205.json').read_bytes());assert old['all_pages_visually_reviewed']
known={row['sha256']:dict(generation='r3',topology=row['topology'],page=row['page'],path=row['current_image'])for row in old['visual_page_evidence']}
log=Q/'manually-viewed-pages.json';manual=json.loads(log.read_bytes())if log.exists()else dict(Classic=[],Branch=[])
if args.topology:manual[args.topology]=sorted(set(manual[args.topology])|set(args.pages))
log.write_bytes((json.dumps(manual,indent=2)+'\n').encode())
for topology,pages in manual.items():
 for n in pages:
  p=B/('render-'+topology.lower()+'-r4a')/('page-'+str(n).zfill(2)+'.png');h=hashlib.sha256(p.read_bytes()).hexdigest();known[h]=dict(generation='r4a',topology=topology,page=n,path=str(p))
rows=json.loads((T/'tl-v7-new-r4a-render-20261205.json').read_bytes());evidence=[]
for row in rows:
 name=row['topology'];verified=[];missing=[]
 for n in range(1,row['pages']+1):
  p=B/('render-'+name.lower()+'-r4a')/('page-'+str(n).zfill(2)+'.png');h=hashlib.sha256(p.read_bytes()).hexdigest()
  if h in known:verified.append(n);evidence.append(dict(topology=name,page=n,current_image=str(p),sha256=h,visual_review_basis=known[h],kind='direct_current_view'if n in manual[name]else'byte_identical_image_previously_visually_reviewed'))
  else:missing.append(n)
 row.update(current_render_pages_manually_reviewed=manual[name],current_render_pages_visually_reviewed=verified,remaining_pages_to_review=missing,all_pages_visually_reviewed=not missing,released=False)
status=dict(kind='timelearner_algorithm_v7_authoring_status',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),current_render_generation='r4a',DOCX_built=True,fields_refreshed=True,topologies=rows,visual_page_evidence=evidence,current_visual_review_count=len(evidence),current_total_pages=sum(r['pages']for r in rows),byte_identical_review_transfer_scope='Exact full PNG SHA256 equality only; no inferred textual/layout similarity.',resolved_source_clarifications=old['resolved_source_clarifications']+['RSTAR-INTRO-006','TABLE-READABILITY-007','PAGINATION-008','BIBLIO-SPACING-009'],all_pages_visually_reviewed=all(r['all_pages_visually_reviewed']for r in rows),whole_document_content_review_complete=False,full_GOST_acceptance=False,formal_bibliographic_review_complete=False,source_assets_archived=False,released=False,new_measurements=False,whole_plan_complete=False,earlier_render_failure='r4 source checksum refused after CRLF byte/normalized LF confusion; recipes corrected without weakening verification; failed render retained externally.')
(V/'authoring-status-20261205.json').write_bytes((json.dumps(status,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(dict(reviewed=len(evidence),total=status['current_total_pages'],remaining={r['topology']:r['remaining_pages_to_review']for r in rows},released=False)))
