import sys,os,concurrent.futures,base64,json
sys.path.insert(0,os.environ['TEMP'])
from tl_data4_ops_20261206 import *
w=(T/'tl_postmigration_code_audit_worker_20261207.py').read_text(encoding='utf-8');compile(w,'audit','exec')
def one(h):
 A=BASE[h]+('/operators/data4-storage-c87b40a877f0-20261206'if h==8 else'/maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206');O=BASE[h]+'/maintenance/PostMigrationClosure-20261207-a1/source-code-audit-a1';cfg=dict(host=str(h),base=BASE[h],actor=A,output=O,archive='//10.245.1.17/disk4tb/Nmsdk-StructTrainExpArchive',job='PostMigration-source-code-audit-'+str(h)+'-20261207-a1');program='CFG='+repr(cfg)+'\n'+w
 pre='from pathlib import Path\nimport base64\np=Path('+repr(O)+');p.mkdir(parents=True,exist_ok=False);(p/"worker.py").write_bytes(base64.b64decode('+repr(base64.b64encode(program.encode()).decode())+'));exec(compile((p/"worker.py").read_bytes(),str(p/"worker.py"),"exec"))\n'
 try:x=remote(h,pre,timeout=2400);save('tl-postmigration-code-audit-'+str(h)+'-ssh-result-20261207.json',x);return dict(host=h,result=x)
 except Exception as e:save('tl-postmigration-code-audit-'+str(h)+'-ssh-error-20261207.json',dict(error=str(e)));return dict(host=h,error=str(e)[-1500:])
with concurrent.futures.ThreadPoolExecutor(2)as p:
 for x in p.map(one,[8,14]):print(json.dumps(x,ensure_ascii=False),flush=True)
