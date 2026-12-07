from pathlib import Path
import json,hashlib
ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
prior=json.loads((ROOT/'qa'/'pre-uml-page-review.json').read_text(encoding='utf-8'))
manifest=json.loads((ROOT/'build-manifest.json').read_text(encoding='utf-8'))
result=[]
for report in manifest['reports']:
    original=next(x for x in prior if x['topology']==report['topology'])
    folder=Path(report['render_directory'])
    pages=sorted(folder.glob('page-*.png'),key=lambda p:int(p.stem.split('-')[-1]))
    assert len(pages)==len(original['pages'])
    records=[]
    for new,old in zip(pages,original['pages']):
        n=int(new.stem.split('-')[-1]);assert n==old['page']
        digest=sha(new)
        records.append(dict(page=n,file=str(new),sha256=digest,previous_file=old['file'],previous_sha256=old['sha256'],identical_to_individually_viewed_page=digest==old['sha256'],new_page_visually_viewed=False))
    result.append(dict(topology=report['topology'],prior_document_sha256=original['document_sha256'],document_sha256=report['sha256'],pages=records,unchanged_pages=sum(x['identical_to_individually_viewed_page'] for x in records),changed_pages=[x['page'] for x in records if not x['identical_to_individually_viewed_page']]))
(ROOT/'qa'/'final-render-page-equivalence.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
print(json.dumps([dict(topology=x['topology'],unchanged_pages=x['unchanged_pages'],changed_pages=x['changed_pages']) for x in result]))
