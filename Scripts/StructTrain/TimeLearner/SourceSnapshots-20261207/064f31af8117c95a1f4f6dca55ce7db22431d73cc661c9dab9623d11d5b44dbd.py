from pathlib import Path
import hashlib,json,socket,subprocess,sys
b=Path('/home/user/timelearner-refactor');actor=b/'source-terminal-production-actor-a3';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.archive_retirement import snapshot
from Scripts.StructTrain.TimeLearner.closed_primary_bundle import validate_manifest,verify_sources
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.native_data_checks import status
from Scripts.StructTrain.TimeLearner.owned_python_job import validate_request
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
def git(p,*args):return subprocess.check_output(['git','-c','maintenance.auto=false','-c','gc.auto=0','-C',str(p),*args],stderr=subprocess.PIPE).decode().strip()
sha=git(actor,'rev-parse','HEAD');assert sha.startswith('e93') and not git(actor,'status','--porcelain')
train='s11-terminal-n4-classic-on-elder-a1';closed=status(b/'readbacks'/(train+'-controller'))
assert not closed['supervisor_live'] and closed['outer']['all_processes_closed']
assert closed['result']['outer_closed'] and all(row['closure']['all_processes_closed'] for row in closed['result']['children_closed'])
assert json.loads((b/'readbacks'/train/'classic-on/process/result.json').read_bytes())['execution']=='timeout'
names=[train,train+'-controller'];inventory=snapshot(b/'readbacks',names);roots=[];units=[]
for name in names:
 root=b/'readbacks'/name
 roots.append(dict(directory=str(root),prefix=name,files={n:{k:r[k] for k in ('bytes','sha256')} for n,r in inventory['regular'][name].items()},links=inventory['links'][name]))
 for p in root.rglob('owned-unit.json'):
  observed=inspect(p.parent);assert observed['all_processes_closed'];units.append(dict(directory=str(p.parent),binding=observed['binding']))
manifest=dict(kind='timelearner_closed_primary_bundle',schema_version=1,base=str(b),roots=roots,closed_units=units,bounds=dict(maximum_file_bytes=2*1024**3,maximum_total_bytes=16*1024**3,maximum_archive_bytes=2*1024**3),scientific_verdict=None)
validate_manifest(manifest);verify_sources(manifest)
name='s11-terminal-n4-classic-timeout-primary-elder-a1';repo=b/'requests/terminal-n4-classic-timeout-primary-a1';control=repo/'Docs/StructTrain/TimeLearner/Experiments/TerminalN4ClassicTimeoutPrimary-20261120';control.mkdir(parents=True,exist_ok=False)
def write(p,v):p.write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8',newline='\n')
write(control/'collection-manifest.json',manifest)
request=dict(kind='timelearner_owned_python_job',schema_version=1,job_id=name,worker_host=socket.gethostname(),execution_root=str(b),tool_commit=sha,limits=dict(memory_bytes=2*1024**3,tasks=32,maximum_wall_seconds=7200),disk=dict(minimum_free_bytes=2*1024**3,maximum_output_bytes=2*1024**3),operation=dict(kind='closed-primary-bundle',manifest=dict(path=str(control/'collection-manifest.json'),sha256=hashlib.sha256((control/'collection-manifest.json').read_bytes()).hexdigest())))
validate_request(request);write(control/'request.json',request);write(control/'declaration.json',dict(original_closed=True,original_result='timeout during terminal summary after native training budget stop',learned_model_saved=False,original_outcome_unchanged=True,scope='Lossless native/controller primary, all659 observation pairs including final incomplete budget observation, original initial state, input/control/runtime and typed process closure. No invented trained model, convergence or recognition result.',scientific_verdict=None))
raw=sys.stdin.buffer.read(65537);assert 0<len(raw)<=65536;(control/'prepare.py').write_bytes(raw);(repo/'.gitattributes').write_text('* -text\n')
for a in (['init','-q'],['config','user.name','TimeLearner Agent'],['config','user.email','timelearner@local'],['add','-f','.'],['commit','-qm','Preserve closed Classic timeout primary without changing scientific outcome']):git(repo,*a)
print(json.dumps(dict(prepared=True,started=False,job=name,request=str(control/'request.json'),controls=git(repo,'rev-parse','HEAD'),source=str(actor),tool_commit=sha,closed_units=len(units),regular_files=sum(len(r['files']) for r in roots),expanded_bytes=sum(v['bytes'] for r in roots for v in r['files'].values()),reservations=Reservations.open_existing(b/'resource-reservations.sqlite3').inspect(),scientific_verdict=None)))
