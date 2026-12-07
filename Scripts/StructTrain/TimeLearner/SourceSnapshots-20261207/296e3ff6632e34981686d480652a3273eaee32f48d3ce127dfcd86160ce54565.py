from tl_remote_api_20261130 import *
import importlib.util
spec=importlib.util.spec_from_file_location('hidden',T/'tl-hidden-dispatch-and-Win14-33-archive-20261130.py');h=importlib.util.module_from_spec(spec);spec.loader.exec_module(h)
old=T/'classic-rs-capacitance-matched-cold-pair-win8-20261130-r4-controls';source=json.loads((old/'request.json').read_bytes());scope=json.loads(json.loads((T/'tl-cycle-Win8-C-On-immutable-archive-scope-and-real-Native-handles-20261130.json').read_bytes())['stdout']);j='Win8-ClassicRs-COn-cold-full-primary-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir()
def git(*args):return subprocess.check_output(['git','-C',str(old),*args])
head=git('rev-parse','HEAD').decode().strip();git('bundle','create',str(D/'parent-controls.bundle'),'HEAD');files={}
for name in git('ls-tree','-r','--name-only','HEAD').decode().splitlines():
 raw=git('show','HEAD:'+name);files[name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
w=(T/'Win14-ClassicRs-roundrobin-cold-full-primary-20261130-controls/worker.py').read_text('utf8');w=w.replace("case=B/'jobs'/q['parent_job']/'round-robin'","case=B/'jobs'/q['parent_job']/'C-On'",1);w=w.replace("rt=load(parent/'..'/q['source_runtime_control']/'runtime.json')","rt=load(Path(q['actual_runtime']))",1);needle="before=_source_snapshot(A,q['actor_commit']);";assert w.count(needle)==1
extra=r'''for phase,owned in closures.items():
  handle=k.OpenProcess(0x101000,False,owned['pid'])
  if handle:
   try:assert api.identity(handle)!={key:owned[key]for key in ['executable','creation_filetime']}or api.wait(handle,0)==0
   finally:k.CloseHandle(handle)
 before=_source_snapshot(A,q['actor_commit']);'''
w=w.replace(needle,extra,1)
needle="for role,root in [('closed-case',case),('SDK',Path(q['sdk'])),('python-source',A)]:";assert w.count(needle)==1
extra=r'''for name,expected in q['immutable_parent_json'].items():
  path=B/'jobs'/q['parent_job']/name;actual=file_record(path);assert actual['size']==expected['bytes']and actual['sha256']==expected['sha256'];files['parent-output/'+name]=path
 for role,root in [('closed-case',case),('SDK',Path(q['sdk'])),('python-source',A)]:'''
w=w.replace(needle,extra,1).replace('timelearner_Classic_Rs_round_robin_closed_cold_case','timelearner_Classic_Rs_COn_closed_cold_case').replace('parent_sequential_control_untouched=True','parent_COff_control_untouched=True');ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=dict(job_id=j,base='D:/Projects/TimeLearnerWorker',actor=source['actor'],actor_commit=source['actor_commit'],sdk=source['sdk'],parent_job=source['job_id'],actual_runtime=scope['actual_runtime'],immutable_parent_json=scope['immutable_parent_json'],parent_control_commit=head,parent_tracked_files=files,archive_marker_sha256='86826b6ef14dd302a29daa7ec93a5075df0e2962f4397d550d19f52d9d615189',worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(h.hidden_dispatch('8',q['base'],j,D,q['actor'],'C:/Python313/python.exe'))
