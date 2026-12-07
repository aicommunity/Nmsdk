from pathlib import Path
import os,sys,json,base64,hashlib,subprocess,importlib.util,concurrent.futures,shutil
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));sys.path.insert(0,'E:/Science-Repo/nmsdk-probe-budget-boundary')
from tl_remote_api_20261130 import remote,pack_controls
from Scripts.StructTrain.TimeLearner.inhibition_launch import windows_control_assets
s=r'''from pathlib import Path
import json,hashlib,subprocess,base64
root=Path('/home/user/TimeLearnerSdkBuilds/h1-ownership-20261203-r2');G=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData/workspaces/M40-structural-inhibition-20261203/M40-inhibition-graph20-response32-gate-20261203-r1/accepted-gate.json')
gate=json.loads(G.read_bytes());C=root/'requests/M40-platform-reference-Git-inputs-20261203-r1';assert not C.exists();C.mkdir();(C/'.gitattributes').write_bytes(b'* -text\n');records={}
for case in ['Classic-Rs-Gen-segment_ei','Branch-Rs-Preinh2_5-both']:
 record=gate['effects'][case]['traces']['enabled0'];raw=Path(record['path']).read_bytes();assert len(raw)==record['size'] and hashlib.sha256(raw).hexdigest()==record['sha256'];(C/(case+'.csv')).write_bytes(raw);records[case]=record
(C/'source-bindings.json').write_text(json.dumps(dict(source_gate=dict(path=str(G),size=G.stat().st_size,sha256=hashlib.sha256(G.read_bytes()).hexdigest()),files=records,new_Native_calls=0),indent=2)+'\n','utf8')
def git(*args,raw=None):return subprocess.check_output(['git','-C',str(C),*args],input=raw,stderr=subprocess.STDOUT)
git('init','-q');git('add','.');git('-c','user.name=TimeLearner','-c','user.email=timelearner@local','commit','-qm','Bind actual platform input traces from accepted H1 gate; no Native')
head=git('rev-parse','HEAD').decode().strip();pack=git('pack-objects','--revs','--stdout',raw=(head+'\n').encode());print(json.dumps(dict(control_commit=head,pack_sha256=hashlib.sha256(pack).hexdigest(),pack=base64.b64encode(pack).decode(),source_records=records)))
'''
r=remote('accepted-order-platform-Git-inputs','17',s,timeout=55)
pack=base64.b64decode(r['pack'],validate=True);assert hashlib.sha256(pack).hexdigest()==r['pack_sha256'];P=T/'tl-platform-reference-Git-inputs-20261203-r1';P.mkdir()
def git(*args,raw=None):return subprocess.check_output(['git','-C',str(P),*args],input=raw,stderr=subprocess.STDOUT)
git('init','-q');git('config','core.autocrlf','false');git('index-pack','--stdin',raw=pack);git('checkout','-qb','codex/declared-platform-inputs',r['control_commit'])
sp=importlib.util.spec_from_file_location('nextcases',T/'tl-accepted-order-Windows-two-next-20261203.py');m=importlib.util.module_from_spec(sp);sp.loader.exec_module(m)
sp=importlib.util.spec_from_file_location('prev',T/'tl-next-inhibition-evaluations-20261203.py');prev=importlib.util.module_from_spec(sp);sp.loader.exec_module(prev)
def one(ip):
 src=prev.configs[0 if ip=='14'else 1]
 if ip=='14':old=T/'Win14-inhibition-Branch-Ns-Preinh2_5-both-20261203-r1-controls';case='Classic-Rs-Gen-segment_ei';job='Win14-inhibition-Classic-Rs-Gen-segei-20261203-r1';closed='win14-inhibition-preinh-both-complete-primary-20261203-r1';prior='win14-inhibition-branchns-preinh-both-recognition-20261203-r1'
 else:old=T/'Win8-inhibition-Branch-Rs-Gen-segei-20261203-r1-controls';case='Branch-Rs-Preinh2_5-both';job='Win8-inhibition-Branch-Rs-Preinh2_5-both-20261203-r1';closed='win8-inhibition-segei-complete-primary-20261203-r1';prior='win8-inhibition-branchrs-segei-recognition-20261203-r1'
 D=T/(job+'-controls');assert D.is_dir() and not(D/'request.json').exists();q=json.loads((old/'request.json').read_bytes());q.update(job_id=job,case_id=case,prior_recognition_closed=prior,prior_archive_complete=closed,other_declared_archive_memory_bytes=0,new_cold_Train=True,not_a_repeat_Train=True,matched_reference_control_commit=r['control_commit'])
 q.pop('prior_archive_catalogue_sha256',None);q.pop('previous_case_not_repeated',None)
 raw=(P/(case+'.csv')).read_bytes();ref=r['source_records'][case];assert len(raw)==ref['size'] and hashlib.sha256(raw).hexdigest()==ref['sha256'];(D/'Linux-enabled-input0.csv').write_bytes(raw)
 (D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');assets=windows_control_assets(q,D);(D/'control-assets-before-dispatch.json').write_text(json.dumps(assets,indent=2)+'\n','utf8')
 launch=json.loads((old/'launch.json').read_bytes());launch.update(task_name='TimeLearner-'+job+'-prepare',worker_script=q['base']+'/controls/'+job+'/worker.py');(D/'launch.json').write_text(json.dumps(launch,indent=2)+'\n','utf8')
 payload=pack_controls(D,'Declare finite next inhibition case with Git-transported exact accepted waveform');payload.update(base=q['base'],job_id=job)
 dispatch=prev.dispatch.replace("C=B/'controls'/(p['job_id']+'-prepare')","C=B/'controls'/p['job_id']")
 result=remote(job+'-dispatch',ip,dispatch.replace('PAYLOAD',repr(payload)),py=src['python']+' -X utf8');rec=dict(dispatch=result,request_sha256=hashlib.sha256((D/'request.json').read_bytes()).hexdigest(),control_assets=assets,matched_input_Git_commit=r['control_commit'])
 (T/(job+'-dispatch.json')).write_text(json.dumps(rec,indent=2)+'\n','utf8');return dict(ip=ip,case_id=case,dispatch=result)
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as ex:
 for f in concurrent.futures.as_completed([ex.submit(one,'14'),ex.submit(one,'8')]):
  try:print(json.dumps(f.result()),flush=True)
  except Exception as e:print(json.dumps(dict(error=repr(e))),flush=True)
