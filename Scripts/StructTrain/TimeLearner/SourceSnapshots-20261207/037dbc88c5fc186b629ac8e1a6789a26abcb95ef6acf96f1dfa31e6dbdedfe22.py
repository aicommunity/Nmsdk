from tl_remote_api_20261130 import *
old=T/'M40-three-GenNs-search-policies-original-Train-archive-20261130-r2-controls';w=(old/'worker.py').read_text('utf8');w=w.replace('import datetime,gc,hashlib,json,os,shutil,sys,threading,time,traceback','import datetime,gc,hashlib,json,os,shutil,subprocess,sys,threading,time,traceback');needle="write(O/'native-closures-and-terminals.json',";assert w.count(needle)==1
extra=r'''for raw in q['source_directories']:
  root=Path(raw)
  for f in root.rglob('loaded-files.json'):
   loaded=load(f)
   for rec in loaded:
    p=Path(rec['path']);actual=file_record(p);assert all(actual[z]==rec[z]for z in('size','sha256'));files['actual-loaded-files/'+rec['sha256']+'/'+p.name]=p
 runtime=load(Path(q['runtime']))
 for role in ['executable','app_ini','compiler']:
  rec=runtime[role];p=Path(rec['path']);actual=file_record(p);assert all(actual[z]==rec[z]for z in('size','sha256'));files['runtime-build/'+role+'-'+p.name]=p
 control_bindings=[]
 for index,raw in enumerate(q['control_roots']):
  root=Path(raw)
  def git(*args):return subprocess.check_output(['git','-C',str(root),*args],stderr=subprocess.STDOUT,timeout=90)
  head=git('rev-parse','HEAD').decode().strip();tracked=git('ls-tree','-r','--name-only','HEAD').decode().splitlines()
  for rel in tracked:assert (root/rel).read_bytes()==git('show','HEAD:'+rel)
  dest=O/('control-'+str(index)+'.bundle');git('bundle','create',str(dest),'HEAD');files['control-Git/'+dest.name]=dest;control_bindings.append(dict(path=str(root),commit=head,tracked_bytes_verified=len(tracked)))
 write(O/'control-Git-bindings.json',control_bindings);files['control-Git-bindings.json']=O/'control-Git-bindings.json'
 write(O/'native-closures-and-terminals.json','''
w=w.replace(needle,extra);ast.parse(w,feature_version=(3,10))
read=r'''from pathlib import Path
import json
p=PAYLOAD;B=Path(p['base']);train=p['source'];seq='COn-same-matrix-recognition-'+p['ip']+'-20261130';conversion='COn-native-recognition-'+p['ip']+'-20261130-r2';terminals=[B/'readbacks'/train/'terminal.json',B/'readbacks'/('COn-full-primary-audit-'+p['ip']+'-20261130')/'terminal.json',B/'readbacks'/conversion/'terminal.json',B/'readbacks'/seq/'terminal.json'];assert all(json.loads(x.read_bytes())['execution']=='completed'for x in terminals);names=[train,train+'-controller','COn-full-primary-audit-'+p['ip']+'-20261130','COn-native-recognition-'+p['ip']+'-20261130',conversion,seq];roots=[]
for n in names:
 for area in ['requests','readbacks']:
  path=B/area/n
  if path.is_dir():roots.append(path)
for n in ['COn-native-recognition-'+p['ip']+'-20261130-recognition',conversion+'-recognition',seq+'-threshold']:
 for path in [B/'requests'/n,B/'readbacks'/n,B/'readbacks'/(n+'-inputs')]:
  if path.is_dir():roots.append(path)
roots.append(B/'readbacks'/(seq+'-primary'));roots.extend([Path(p['sdk']),B/'operators/count-C-factor-87cb3f4e-20261130']);groups=sorted(set(str(x.parent)for root in roots for x in root.rglob('owned-unit.json')));controls=[str(x)for x in roots if x.parent==B/'requests'and(x/'.git').exists()];owners=[str(x/'owner.json')for x in roots if x.parent==B/'readbacks'and(x/'owner.json').is_file()];print(json.dumps(dict(source_directories=[str(x)for x in roots],contained_groups=groups,control_roots=controls,closed_owner_files=owners,terminal_files=[str(x)for x in terminals])))
'''
for ip,b,src,sdk,floor in [('17','/media/user/Data/TimeLearnerRefactor','branch-nsgen-con-m40-20261130-r2','/media/user/Data/TimeLearnerRefactor/source-Linux-window2-build-agent-20261129',16),('12','/home/user/Nmsdk-experiments','classic-nsgen-con-jump12-20261130-r2','/home/user/Nmsdk-operators/observer-recorded-phase-Pulse0d-20261130',32)]:
 j='COn-Train-actual-Test-complete-primary-'+ip+'-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();(D/'worker.py').write_text(w,'utf8');paths=remote('COn-complete-primary-scope-'+ip,ip,read.replace('PAYLOAD',repr(dict(base=b,ip=ip,source=src,sdk=sdk))));q=dict(kind='timelearner_closed_COn_original_Train_and_actual_Test_primary',schema_version=1,job_id=j,unit='timelearner-'+j,base=b,actor=b+'/operators/count-C-factor-87cb3f4e-20261130',actor_commit='87cb3f4e1d7f8286aa27229840fc3d11bac8b8c2',floor=floor*1024**3,archive='/media/user/Data/Nmsdk-StructTrainExpArchive'if ip=='17'else'/mnt/disk4tb/Nmsdk-StructTrainExpArchive',maximum_expanded_bytes=8*1024**3,catalogue_kind='timelearner_COn_original_Train_actual_Test_complete_primary',catalogue_relative='experiments/2026-11-30/'+j+'.json',SDK_included=True,runtime=b+'/requests/'+src+'/runtime.json',**paths,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(ip,control_dispatch(ip,b,j,D,memory=3*1024**3,wall=19000))
