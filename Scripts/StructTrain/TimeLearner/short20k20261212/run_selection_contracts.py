"""Exercise the actual frozen selector AST on Elder under a positive Main."""
import sys,subprocess,json
from pathlib import Path
sys.dont_write_bytecode=True
code='''import sys,json,hashlib,ast,copy
from pathlib import Path
B=Path('/home/user/dendr-timelearner2');H=Path('/home/user/timelearner-refactor');M=Path('/mnt/disk4tb/Nmsdk-DendrTimeLearner-2-Work');S=M/'sdk/short20k-sdk-20261212-a1';C=M/'controls/short20k-evaluation-queue-20261212-a2';O=B/'readbacks/short20k-selection-contracts-20261212-a1';assert not O.exists();O.mkdir();sys.dont_write_bytecode=True;sys.path.insert(0,str(S))
from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
main=Reservations.open_existing(H/'resource-reservations.sqlite3');lease=main.reserve('dtl2-short20k-selection-contracts-20261212-a1',[dict(path=str(C),access='read'),dict(path=str(S),access='read'),dict(path=str(O),access='write')],ttl_seconds=600,demands=dict(memory_bytes=1024**3,disk_bytes=32*1024**2,slots=1))
try:
 raw=(C/'worker.py').read_bytes();q=json.loads((C/'request.json').read_bytes());sha=hashlib.sha256(raw).hexdigest();assert sha==q['worker_sha256'];tree=ast.parse(raw);outer=next(n for n in tree.body if isinstance(n,ast.Try));selection=next(n for n in outer.body if isinstance(n,ast.For) and isinstance(n.target,ast.Name) and n.target.id=='method');program=compile(ast.fix_missing_locations(ast.Module(body=[selection],type_ignores=[])),'actual-frozen-selection','exec')
 tests=[('priority_F1',dict(classic=(True,True,True)),{'classic':('F1','F')}),('fallback_F5',dict(classic=(False,False,True)),{'classic':('F5',)}),('valid_F_cannot_open_Test_alone',dict(classic=(True,False,False)),{'classic':()}),('F_not_admitted_without_own_Cal',dict(classic=(False,True,True)),{'classic':('F1',)}),('independent_topologies_max4',dict(classic=(True,True,True),branch=(True,False,True)),{'classic':('F1','F'),'branch':('F5','F')})];passed=[]
 for name,case,expected in tests:
  rows=[];values={};reads=[]
  for method,flags in case.items():
   for variant,good in zip(('F','F1','F5'),flags):
    job='short20k-cal-'+method+'-'+variant.lower()+'-20261212-a1';rows.append(dict(job=job,variant=variant,Cal_passed=good));values[job]=dict(selected_model_path='/frozen/'+job,selected_model_sha256='a'*64,selected_model_revision='b'*64,threshold=.1)
  def read(p):
   assert p.name=='result.json' and p.parent.name in values and '-cal-' in p.parent.name;reads.append(str(p));return copy.deepcopy(values[p.parent.name])
  ns=dict(cal_rows=rows,admissions=[],choices=[],read=read,B=Path('/source'));exec(program,ns);admitted=ns['admissions'];assert len(admitted)<=4
  for method,variants in expected.items():assert {r['job'] for r in admitted if '-'+method+'-' in r['job']}=={'short20k-test-'+method+'-'+v.lower()+'-20261212-a1' for v in variants}
  assert len(reads)==len(admitted);passed.append(dict(name=name,passed=True,Test_models=len(admitted),read_only_closed_Cal_results=True))
 assert hashlib.sha256((C/'worker.py').read_bytes()).hexdigest()==sha and main.owned_lease(lease['token'])['state']=='held'
 result=dict(kind='dendr_timelearner2_short20k_actual_selector_contracts',schema_version=1,execution='completed',validity='valid',source_job=q['job_id'],source_worker_sha256=sha,checks=passed,checks_passed=len(passed),Native_calls=0,model_windows=0,scientific_DATA_decoders=0,positive_owned_Main=True,source_unchanged=True)
finally:main.release(lease['token'],note='Five actual selector AST contracts closed; zero Native/model/DATA calls')
(O/'terminal.json').write_text(json.dumps(result,indent=2)+'\\n');print(json.dumps(result))
'''
r=subprocess.run(['ssh','-o','BatchMode=yes','-J','user@10.245.1.12','user@10.245.1.11','python3 -B -'],input=code,capture_output=True,text=True,timeout=60,creationflags=0x08000000);assert r.returncode==0,r.stderr;p=Path(__file__).with_name('selection-contracts.json');p.write_bytes((json.dumps(json.loads(r.stdout),indent=2)+'\n').encode());print(r.stdout)
