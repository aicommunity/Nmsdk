import os,sys,json,base64,gzip,ast,concurrent.futures
sys.path.insert(0,os.environ['TEMP']);from tl_data4_ops_20261206 import *
known={l.split(' ',1)[0]for p in T.glob('tl-postmigration-published-objects-*-20261207.utf8.txt')for l in p.read_text(encoding='utf-8').splitlines()if len(l.split(' ',1)[0])==40};encoded=base64.b64encode(gzip.compress(('\n'.join(sorted(known))+'\n').encode('ascii'))).decode();module=(R/'Scripts/StructTrain/TimeLearner/workers/audit_retirement_sources.py').read_text(encoding='utf-8');old=(T/'tl_postmigration_code_audit_worker_20261207.py').read_text(encoding='utf-8');header=old.split('try:\n O.mkdir',1)[0];body='''try:
 namespace={'__name__':'retained_source_audit'};exec(compile(SOURCE,'published-retained-source-audit.py','exec'),namespace);result=namespace['run'](CFG);print(json.dumps(result),flush=True)
except BaseException as e:
 write_json_record(O/'failure.json',dict(error=repr(e),traceback=traceback.format_exc(),sources_deleted=0),output_root=O);raise
finally:
 stop.set()
 if t:t.join(15)
 if lease:reg.release(lease['token'],note='Read-only audit of retained source completed')
'''
tree=ast.parse((T/'tl_postmigration_hidden_windows_audit_20261207.py').read_text(encoding='utf-8'));wrapper=ast.literal_eval(next(n.value for n in tree.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='wrapper'for t in n.targets)));fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef)and n.name=='one');boot=ast.literal_eval(next(n.value for n in fn.body if isinstance(n,ast.Assign)and any(isinstance(t,ast.Name)and t.id=='boot'for t in n.targets)))
def one(h):
 A=BASE[h]+'/operators/data4-storage-b6476d7bfcfa-20261206';O=BASE[h]+'/maintenance/PostMigrationClosure-20261207-a1/tail-source-audit-a1';cfg=dict(host=str(h),base=BASE[h],actor=A,output=O,archive='/media/user/Data/Nmsdk-StructTrainExpArchive'if h==17 else'//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive'if h==14 else'/mnt/disk4tb/Nmsdk-StructTrainExpArchive',job='Tail-source-audit-'+str(h)+'-20261207-a1',published_git_ids_gzip=encoded,preserved_sources=json.loads((T/'tl-postmigration-published-source-shas-20261207.json').read_bytes()),rows=json.loads((T/f'tl-completed-retirement-exceptions-{h}-20261207.json').read_bytes())['rows'],source_commit='c345252bdbc5e63235bac32850b670cc2ee89175');program='CFG='+repr(cfg)+'\nSOURCE='+repr(module)+'\n'+header+body
 if h!=14:x=launch(h,A,O,program,'Data4-retained-source-audit',memory=2*1024**3,wall=14400)
 else:
  full='CFG='+repr(cfg)+'\nINNER='+repr(program)+'\n'+wrapper;b=dict(actor=A,output=O,program=base64.b64encode(full.encode()).decode(),taskname='TimeLearner-TailSourceAudit-14-20261207-a1');x=remote(h,'CFG='+repr(b)+'\n'+boot,120)
 save('tl-tail-source-audit-'+str(h)+'-launch-20261207.json',x);return dict(host=h,output=O)
with concurrent.futures.ThreadPoolExecutor(3)as p:
 for x in p.map(one,[17,12,14]):print(json.dumps(x),flush=True)
