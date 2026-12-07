from pathlib import Path
import os,sys,json,base64,hashlib,subprocess
T=Path(os.environ['TEMP']);sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''from pathlib import Path
import json,subprocess,hashlib,base64,shutil
B=Path('/media/user/Data/TimeLearnerRefactor');N=B/'readbacks/M40-ClassicRs-AsymRm-C1nF-Cquarter-cold-pair-20261201/tau_h0_cquarter/train/native';C=B/'requests/M40-ClassicRs-quarter-source-for-budget32-20261201'
assert not C.exists()
def rec(p):
 raw=p.read_bytes();return dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest())
job=json.loads((N/'job.json').read_bytes());initial=json.loads((N/'initial-state.json').read_bytes());assert job['sha256']=='120eae17fed0398da94435db48e9994336ca1c86ee8109c37771348a50ef8fd1';assert initial['training_started']is False and initial['dynamics_checkpoint']is False
cat=B.parent/'Nmsdk-StructTrainExpArchive/experiments/2026-12-01/M40-ClassicRs-AsymRm-Cpair-full-primary-audit-20261201-r2.json';assert rec(cat)['sha256']=='5ddabd96854accc768b94d140f77e42df0788e2bb64617427e8a832014270a60'
C.mkdir();(C/'.gitattributes').write_bytes(b'* -text\n');records={}
for name,target in [('job.json','source-job.json'),('initial-state.json','source-initial.json')]:
 p=N/name;assert p.stat().st_size<4*1024**2;shutil.copyfile(p,C/target);records[target]=rec(p)
provenance=dict(kind='timelearner_original_Classic_Rs_quarter_cold_inputs',schema_version=1,source_files=records,source_job_sha256=job['sha256'],source_model_revision=initial['identity']['sha256'],source_full_primary_catalogue=rec(cat),source_execution_file=rec(N/'execution.json'),source_training_outcome='budget_exhausted',contains_trained_model=False,new_Native_calls=0)
(C/'source-provenance.json').write_text(json.dumps(provenance,indent=2)+'\n',encoding='utf-8')
for a in [('init','-q','-b','codex/Rs-quarter-source'),('config','user.name','TimeLearner worker'),('config','user.email','timelearner@localhost'),('config','gc.auto','0'),('add','.'),('commit','-qm','Bind original cold Classic Rs quarter model inputs for finite search followup')]:subprocess.run(['git','-C',str(C),*a],check=True,capture_output=True,timeout=60)
commit=subprocess.check_output(['git','-C',str(C),'rev-parse','HEAD'],text=True).strip();pack=subprocess.check_output(['git','-C',str(C),'pack-objects','--stdout','--revs'],input=(commit+'\n').encode());print(json.dumps(dict(commit=commit,source_controls=str(C),pack_sha256=hashlib.sha256(pack).hexdigest(),pack=base64.b64encode(pack).decode(),source=provenance,budgets=job['configuration']['composite_measurement'])))
'''
v=remote('M40-Rs-quarter-cold-Git-source-20261201','17',s,timeout=60)
D=T/'tl-ClassicRs-quarter-original-cold-Git-20261201';assert not D.exists();D.mkdir();raw=base64.b64decode(v['pack'],validate=True);assert hashlib.sha256(raw).hexdigest()==v['pack_sha256']
for args in [('init','-q'),('config','core.autocrlf','false'),('config','core.eol','lf')]:subprocess.run(['git','-C',str(D),*args],check=True,capture_output=True)
subprocess.run(['git','-C',str(D),'index-pack','--stdin'],input=raw,check=True,capture_output=True)
subprocess.run(['git','-C',str(D),'checkout','-qb','codex/bound-source',v['commit']],check=True,capture_output=True)
for n,r in v['source']['source_files'].items():assert hashlib.sha256((D/n).read_bytes()).hexdigest()==r['sha256']
(T/'tl-ClassicRs-quarter-cold-source-Git-20261201.json').write_text(json.dumps({k:x for k,x in v.items()if k!='pack'},indent=2)+'\n',encoding='utf-8')
print(json.dumps(dict(local=str(D),commit=v['commit'],pack_bytes=len(raw),cold_identity=v['source']['source_model_revision'],composite_limits=v['budgets'])))
