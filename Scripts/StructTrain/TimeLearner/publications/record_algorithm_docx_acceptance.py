"""Record page QA from an explicit human review for exact newly rendered bytes.

The command never records scientific/editorial acceptance or releases a report.
It neither renders a document nor substitutes a blanket flag for page evidence.
"""
import argparse
import hashlib
import importlib.metadata
import json
from pathlib import Path


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def record(manifest_path, review_path):
    from pypdf import PdfReader
    manifest=json.loads(Path(manifest_path).read_bytes());review=json.loads(Path(review_path).read_bytes())
    if (review.get('kind')!='timelearner_algorithm_docx_human_page_review' or review.get('schema_version')!=1
            or review.get('renderer')!='documents/render_docx.py'):
        raise ValueError('Explicit canonical-renderer human review required')
    for document in (manifest,review):
        if len(document['reports'])!=2 or {r['topology']for r in document['reports']}!={'Classic','Branch'}:
            raise ValueError('Both distinct reports require page review')
    reports=[]
    for report in manifest['reports']:
        evidence=next(r for r in review['reports']if r['topology']==report['topology'])
        document=Path(report['document']);folder=Path(report['render_directory']).resolve(strict=True)
        if sha(document)!=report['sha256']or evidence['document_sha256']!=report['sha256']:
            raise ValueError('Human review is not bound to the actual document')
        pdf=folder/(document.stem+'.pdf')
        if sha(pdf)!=evidence['PDF_sha256']:raise ValueError('Rendered PDF changed')
        count=len(PdfReader(pdf).pages)
        pages=sorted(folder.glob('page-*.png'),key=lambda p:int(p.stem.split('-')[-1]))
        if count<=0 or len(pages)!=count or [int(p.stem.split('-')[-1])for p in pages]!=list(range(1,count+1)):
            raise ValueError('All PDF pages must have contiguous PNG counterparts')
        reviewed=evidence['pages']
        if len(reviewed)!=count:raise ValueError('An individual review is required for every page')
        for i,(page,item)in enumerate(zip(pages,reviewed),1):
            if (item.get('page')!=i or item.get('sha256')!=sha(page) or item.get('visually_viewed')is not True
                    or item.get('native_pixel_size_inspected')is not True):
                raise ValueError('Unreviewed or changed page')
        reports.append(dict(topology=report['topology'],document_sha256=report['sha256'],pages=count,
                            all_pages_visually_viewed=True,PDF_sha256=sha(pdf),page_records=reviewed))
    return dict(kind='timelearner_algorithm_docx_visual_review',schema_version=1,reports=reports,
                human_review_sha256=sha(review_path),render_and_visual_QA_complete=True,
                page_counter=dict(package='pypdf',version=importlib.metadata.version('pypdf')),
                editorial_acceptance=False,full_scientific_acceptance=False,all_33_unconditionally_closed=False,released=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('manifest','review','output'):p.add_argument('--'+name,required=True)
    a=p.parse_args();result=record(a.manifest,a.review)
    with Path(a.output).open('x',encoding='utf-8',newline='\n')as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')


if __name__=='__main__':main()
