from pathlib import Path
import json,hashlib,os,sys
from pypdf import PdfReader
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');V=R/'Docs/StructTrain/TimeLearner/AlgorithmDescriptions/revision7';B=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-05-revision7-authoring-a2');T=Path(os.environ['TEMP']).resolve()
sys.path.insert(0,str(R));from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
old=json.loads((V/'authoring-status-r5cd-20261205.json').read_bytes());rows=[]
for topology,prev in [('Classic','r5c'),('Branch','r5d')]:
    out=B/('render-'+topology.lower()+'-r6d');manifest=json.loads((out/'render-manifest.json').read_bytes())
    source=next(z for z in old['topologies']if z['topology']==topology);assert source['all_pages_visually_reviewed']
    previous=B/('render-'+topology.lower()+'-'+prev)
    earlier={hashlib.sha256(p.read_bytes()).hexdigest():int(p.stem.split('-')[-1])for p in previous.glob('page-*.png')}
    pages=PdfReader(str(out/('TimeLearner'+topology+'Algorithms.ru.pdf'))).pages
    entries=[]
    for p in sorted(out.glob('page-*.png')):
        n=int(p.stem.split('-')[-1]);raw=p.read_bytes();digest=hashlib.sha256(raw).hexdigest();text=pages[n-1].extract_text()or''
        entries.append(dict(page=n,path=str(p),bytes=len(raw),sha256=digest,exact_prior_visual_page=earlier.get(digest),text_prefix=text[:110],text_characters=len(text),method=('exact_full_PNG_SHA256_transfer'if digest in earlier else 'pending_full_page_visual_inspection')))
    assert len(entries)==manifest['pages'] and [z['page']for z in entries]==list(range(1,manifest['pages']+1))
    rows.append(dict(topology=topology,render_manifest=manifest,pages=entries,transferred_pages=[z['page']for z in entries if z['exact_prior_visual_page']is not None],pending_pages=[z['page']for z in entries if z['exact_prior_visual_page']is None]))
result=dict(kind='timelearner_algorithm_v7_final_page_review_plan',schema_version=1,generation='r6d',previous_full_review='authoring-status-r5cd-20261205.json',topologies=rows,all_pages_visually_reviewed=False,released=False)
write_json_record(T/'tl-v7-r6d-page-review-plan-20261205.json',result,output_root=T)
for z in rows:
    print(json.dumps({k:z[k]for k in ['topology','transferred_pages','pending_pages']},ensure_ascii=False))
    print('method/formula pages',[(p['page'],p['text_prefix'])for p in z['pages']if p['page']<33])
