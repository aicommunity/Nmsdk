from pathlib import Path
import json,hashlib,os,sys,argparse
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');V=R/'Docs/StructTrain/TimeLearner/AlgorithmDescriptions/revision7';B=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-05-revision7-authoring-a2');T=Path(os.environ['TEMP']).resolve()
sys.path.insert(0,str(R));from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
def digest(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def build():
    old=json.loads((V/'authoring-status-r5cd-20261205.json').read_bytes());reviewed={}
    for z in old['topologies']:
        assert z['all_pages_visually_reviewed']
        prev=B/('render-'+z['topology'].lower()+('-r5c'if z['topology']=='Classic'else'-r5d'))
        for p in prev.glob('page-*.png'):reviewed[digest(p)]=dict(source='prior_all_page_acceptance',path=str(p))
    # These three complete r6d pages were inspected before the floor-glyph fix;
    # the defective r6d page21 is deliberately not credited.
    for n in [22,23,25]:
        p=B/'render-classic-r6d'/('page-'+str(n).zfill(2)+'.png');reviewed[digest(p)]=dict(source='manually_viewed_r6d_page',path=str(p))
    batches=[]
    for p in sorted(T.glob('tl-v7-final-r6e-manual-page-batch-20261205-*.json')):
        d=json.loads(p.read_bytes());assert d['generation']=='r6e' and d['full_page_resolution_inspected']
        for z in d['pages']:
            assert digest(Path(z['path']))==z['sha256'];reviewed[z['sha256']]=dict(source=p.name,path=z['path'])
        batches.append(p.name)
    rows=[];unique_pending={}
    for t in ['Classic','Branch']:
        out=B/('render-'+t.lower()+'-r6e');m=json.loads((out/'render-manifest.json').read_bytes());pages=[]
        assert digest(Path(m['render_copy_DOCX']['path']))==m['render_copy_DOCX']['sha256']
        for p in sorted(out.glob('page-*.png')):
            h=digest(p);n=int(p.stem.split('-')[-1]);z=dict(topology=t,page=n,path=str(p),sha256=h,credited_by=reviewed.get(h));pages.append(z)
            if h not in reviewed:unique_pending.setdefault(h,[]).append(dict(topology=t,page=n))
        assert len(pages)==m['pages'];rows.append(dict(topology=t,pages=pages,manifest=m,reviewed=sum(z['credited_by']is not None for z in pages)))
    return dict(kind='timelearner_algorithm_v7_final_full_page_QA_progress',schema_version=1,generation='r6e',topologies=rows,manual_batches=batches,total_pages=sum(len(z['pages'])for z in rows),credited_pages=sum(z['reviewed']for z in rows),unique_pending_groups=list(unique_pending.values()),all_pages_visually_reviewed=not unique_pending,released=False)
def main():
    p=argparse.ArgumentParser();p.add_argument('--batch');p.add_argument('--topology',choices=['Classic','Branch']);p.add_argument('--pages');p.add_argument('--note',default='No clipping, overlap, broken glyphs, stranded captions, or unreadable labels observed.');p.add_argument('--progress-output');a=p.parse_args()
    if a.batch:
        assert a.topology and a.pages
        nums=[int(z)for z in a.pages.split(',')];assert len(nums)==len(set(nums));records=[]
        for n in nums:
            x=B/('render-'+a.topology.lower()+'-r6e')/('page-'+str(n).zfill(2)+'.png');records.append(dict(page=n,path=str(x),sha256=digest(x)))
        write_json_record(T/('tl-v7-final-r6e-manual-page-batch-20261205-'+a.batch+'.json'),dict(kind='timelearner_algorithm_manual_full_page_visual_review',schema_version=1,generation='r6e',topology=a.topology,full_page_resolution_inspected=True,pages=records,observations=a.note),output_root=T)
    d=build()
    if a.progress_output:write_json_record(T/a.progress_output,d,output_root=T)
    print(json.dumps(dict(total_pages=d['total_pages'],credited_pages=d['credited_pages'],unique_pending=len(d['unique_pending_groups']),next_groups=d['unique_pending_groups'][:24]),ensure_ascii=False))
if __name__=='__main__':main()
