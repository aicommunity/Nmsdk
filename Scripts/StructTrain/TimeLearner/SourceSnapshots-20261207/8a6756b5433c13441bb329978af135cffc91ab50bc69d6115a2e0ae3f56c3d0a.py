import sys,os,json,subprocess,hashlib,ast
from pathlib import Path
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();path='Tests/Integration/Libraries/Test_PulseLib_LegacyGrowthRouting.cpp'
raw=subprocess.check_output(['git','-C',str(R),'show',head+':'+path]);blob=subprocess.check_output(['git','-C',str(R),'rev-parse',head+':'+path],text=True).strip()
old=T/'M40-matched-scientific-two-fixtures-build-20261204-r5-controls';q=json.loads((old/'request.json').read_bytes());w=(old/'worker.py').read_text('utf8')
def change(a,b):
 global w
 assert w.count(a)==1,(a,w.count(a));w=w.replace(a,b)
lines=w.splitlines(True);w=''.join(line for line in lines if not line.startswith(" req(file_record(C/'evaluation-fixture.cpp')") and not line.startswith(' evaluation_obj='))
change("args.insert(1,str(evaluation_obj));",'')
change("manifest['evaluation_fixture_Git']=q['evaluation_fixture_Git'];manifest['evaluation_fixture_source']=file_record(C/'evaluation-fixture.cpp');",'')
change(",evaluation_fixture_Git=q['evaluation_fixture_Git']",'')
w=w.replace('Test_PulseLib_MatchedTraining','Test_PulseLib_LegacyGrowthRouting').replace('matched-training.o','legacy-growth-routing.o')
ast.parse(w)
job='M40-legacy-growth-routing-old-SDK-build-20261204-r2';D=T/(job+'-controls');assert not D.exists();D.mkdir()
q.pop('evaluation_fixture_Git');q.update(job_id=job,unit='tl-'+job,build_output='/home/user/TimeLearnerCadenceOutputs/'+job,fixture_Git=dict(repository='https://github.com/aicommunity/Nmsdk.git',commit=head,path=path,blob=blob,sha256=hashlib.sha256(raw).hexdigest()),fixture_sha256=hashlib.sha256(raw).hexdigest(),purpose='Build actual scheduler legacy growth routing regression against original unchanged SDK. Native execution is separately owned; expect old routing defect, not a scientific Train. No source or runtime of existing jobs is modified.')
(D/'worker.py').write_text(w,'utf8');(D/'fixture.cpp').write_bytes(raw);q['worker_sha256']=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest()
(D/'request.json').write_text(json.dumps(q,ensure_ascii=False,indent=2)+'\n','utf8')
r=control_dispatch('17',q['base'],job,D,memory=11*1024**3,wall=2200);(T/(job+'-dispatch.json')).write_text(json.dumps(r,indent=2),'utf8')
print(json.dumps(dict(job=job,fixture_commit=head,dispatch=r)))
