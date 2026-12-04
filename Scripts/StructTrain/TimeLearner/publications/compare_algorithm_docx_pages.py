"""Compare actual new page PNG hashes with an explicit prior human review.

This comparison never grants visual, editorial or scientific acceptance.
Changed pages still require actual inspection at their native pixel size.
"""
import argparse
import hashlib
import json
from pathlib import Path


def compare(manifest, prior_review):
    manifest=json.loads(Path(manifest).read_bytes());prior=json.loads(Path(prior_review).read_bytes())
    result=[]
    for report in manifest['reports']:
        if hashlib.sha256(Path(report['document']).read_bytes()).hexdigest()!=report['sha256']:
            raise ValueError('Document changed after its build manifest')
        original=next(r for r in prior['reports']if r['topology']==report['topology'])
        old={r['page']:r for r in original['page_records']}
        pages=sorted(Path(report['render_directory']).glob('page-*.png'),key=lambda p:int(p.stem.split('-')[-1]))
        if [int(p.stem.split('-')[-1])for p in pages]!=list(range(1,len(pages)+1))or not pages:
            raise ValueError('Contiguous actual rendered pages required')
        rows=[]
        for i,page in enumerate(pages,1):
            sha=hashlib.sha256(page.read_bytes()).hexdigest();basis=old.get(i,{})
            rows.append(dict(page=i,sha256=sha,prior_sha256=basis.get('sha256'),
                identical_to_individually_viewed_page=bool(basis.get('visually_viewed'))and sha==basis.get('sha256'),
                new_page_visually_viewed=False))
        result.append(dict(topology=report['topology'],document_sha256=report['sha256'],pages=rows,
                           changed_pages=[r['page']for r in rows if not r['identical_to_individually_viewed_page']]))
    return dict(kind='timelearner_algorithm_docx_page_equivalence',schema_version=1,reports=result,
                render_and_visual_QA_complete=False,editorial_acceptance=False,full_scientific_acceptance=False,released=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('manifest','prior-review','output'):p.add_argument('--'+name,required=True)
    a=p.parse_args();result=compare(a.manifest,a.prior_review)
    with Path(a.output).open('x',encoding='utf-8',newline='\n')as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')


if __name__=='__main__':main()
