from pathlib import Path
import os,json,ast,sys,hashlib,re
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
old=T/'Worker4-inhibition-NextRs-SegEINs-independent40-gallery80-20261203-r2-controls'
w=(old/'worker.py').read_text('utf8');needle="identity=(case+'-'+phase).replace('_','-');"
assert w.count(needle)==1;w=w.replace(needle,"identity=(case+'-'+phase).replace('_','-').lower();")
assert 'sha240' not in w;ast.parse(w,feature_version=(3,10))
j='Worker4-inhibition-NextRs-SegEINs-independent40-gallery80-20261203-r3';D=T/(j+'-controls');D.mkdir()
q=json.loads((old/'request.json').read_bytes());q.update(job_id=j,unit='tl-'+j,worker_sha256=hashlib.sha256(w.encode()).hexdigest(),preserved_preparation_refusals=['r1: hash field typo, refused before restore','r2: uppercase presentation ID refused before analysis/rendering; full2438 files restored and preserved; no Native'])
ids=[(c+'-'+p).replace('_','-').lower()for c,ph in [('Branch-Rs-Gen-next_segment',['baseline','Test']),('Branch-Ns-Gen-segment_ei',['baseline','confirmation','Test'])]for p in ph]
assert len(ids)==len(set(ids))==5 and all(re.fullmatch('[a-z0-9][a-z0-9_-]{0,99}',s)for s in ids)
q['presentation_ids_preflight']=ids;(D/'worker.py').write_bytes(w.encode());(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8')
r=control_dispatch('4',q['base'],j,D,memory=8*1024**3,wall=18600)
(T/(j+'-dispatch.json')).write_text(json.dumps(r,indent=2)+'\n','utf8');print(json.dumps(r))
