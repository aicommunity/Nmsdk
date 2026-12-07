import os,sys,json,ast,inspect,concurrent.futures,hashlib
sys.path.insert(0,os.environ['TEMP']);from tl_data4_ops_20261206 import *
import tl_postmigration_launch_retirement_a2_20261207 as m
master=json.loads((T/'tl-postmigration-source-preservation-manifest-20261207.json').read_bytes())['entries'];external={r['sha256']for r in master if r['classification']in('third_party_external_archive','generated_transport_payload_external_archive')};review=json.loads((T/'tl-tail-source-audit-14-20261207/reviewed-source-audit.json').read_bytes())['rows'];external.update(r['sha256']for r in review if r['classification'].startswith('archived_'));TAIL_CONFIGS={}
for h in(17,12,14):
 A=BASE[h]+'/operators/data4-storage-339bf40299af-20261206';O=BASE[h]+'/maintenance/PostMigrationClosure-20261207-a1/retire-completed-tails-a1';cat=json.loads((T/f'tl-completed-tail-catalogue-{h}-20261207.json').read_bytes());allowed=list(m.ALLOWED[h]);
 if h==17:allowed.append(BASE[h])
 protected=[A,O,BASE[h]+'/operators',BASE[h]+'/maintenance',BASE[h]+'/resource-reservations.sqlite3',BASE[h]+'/resource-reservations.sqlite3-wal',BASE[h]+'/resource-reservations.sqlite3-shm']
 if h==14:protected.extend(BASE[h]+'/'+x for x in('downloads','tools','reporting-libs-heldout-dm5','vcpkg','python','SDK','sdk'))
 TAIL_CONFIGS[h]=dict(actor=A,output=O,catalogue=cat['path'],catalogue_sha256=cat['sha256'],allowed_roots=allowed,protected_roots=protected,external_source_exemptions=sorted(external),preserved_sources=json.loads((T/'tl-postmigration-published-source-shas-20261207.json').read_bytes()),clear_readonly=h==14,source_history_commit='b63ed4b01e8a8f050b2c91d61ead4230ba31121c',worker_source_commit='be8b3602d630cd3228ccb4f64aab8aeabe181190',job='Retire-completed-tail-'+str(h)+'-20261207-a1')
m.__dict__['TAIL_CONFIGS']=TAIL_CONFIGS
# Adjust constructor metadata before embedding the immutable worker text.
tree=ast.parse(inspect.getsource(m.one));fn=tree.body[0];body=[]
for n in fn.body:
 if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='program'for t in n.targets):body.extend(ast.parse('cfg.update(TAIL_CONFIGS[h]); A=cfg["actor"]; O=cfg["output"]').body)
 body.append(n)
fn.body=body
class TaskName(ast.NodeTransformer):
 def visit_Constant(self,n):
  if isinstance(n.value,str)and n.value=='TimeLearner-RetireMigratedMembers-':return ast.copy_location(ast.Constant('TimeLearner-RetireCompletedTails-'),n)
  return n
exec(compile(ast.fix_missing_locations(TaskName().visit(tree)),'tail-constructor','exec'),m.__dict__)
m.WRAP='from pathlib import Path\nimport sys,json,hashlib,os\nO=Path(CFG["output"]);assert hashlib.sha256(Path(CFG["catalogue"]).read_bytes()).hexdigest()==CFG["catalogue_sha256"];os.link(Path(CFG["trackedfile"]),O/"tracked-files.json")\nns={"__name__":"retirement_worker"};exec(compile(INNER,str(O/"retirement-worker-source.py"),"exec"),ns);ns["main"](CFG)\n'
def one(h):
 # Admission begins only after the previous writer's kernel closure.
 c='''from pathlib import Path
import sys,json
B=Path(BASE);sys.path.insert(0,str(B/'operators/data4-storage-339bf40299af-20261206'));O=B/'maintenance/PostMigrationClosure-20261207-a1/tail-source-audit-a1'
if HOST==14:
 from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
 api,k=_kernel();assert not live(api,k,json.loads((O/'owner.json').read_bytes()));q=task('TimeLearner-TailSourceAudit-14-20261207-a1');assert q['state']==3 and q['instances']==0,q
else:
 from Scripts.StructTrain.TimeLearner.contained_process import inspect
 assert inspect(O/'contained')['all_processes_closed']
print(json.dumps(dict(writer_closed=True)))
''';closed=remote(h,'HOST='+repr(h)+'\nBASE='+repr(BASE[h])+'\n'+c,90);save('tl-completed-tail-predecessor-'+str(h)+'-closed-20261207.json',closed);x=m.one(h);return x
if __name__=='__main__':
 with concurrent.futures.ThreadPoolExecutor(3)as p:
  for x in p.map(one,[17,12,14]):print(json.dumps(x),flush=True)
