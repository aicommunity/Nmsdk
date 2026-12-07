from tl_data4_ops_20261206 import *
c='''from pathlib import Path
import json,base64,os
B=Path('C:/Projects/TimeLearnerWorker');p=B/'jobs/windows-prepared-long-model-threshold-a2.lock';r={'closed_job_lock':{'path':str(p),'exists':p.exists()}}
if p.is_file():
 s=p.stat();assert s.st_size<65536;r['closed_job_lock'].update(bytes=s.st_size,content_base64=base64.b64encode(p.read_bytes()).decode())
p=B/'bt-a3';r['bt_a3']={'path':str(p),'children':[q.name for q in p.iterdir()][:30],'classification':'third_party_build_cache_no_experiment_results','retained_untouched':True}
print(json.dumps(r))
''';x=remote(14,c);save('tl-data4-host14-last-metadata-20261207.json',x);print(json.dumps(x,ensure_ascii=False))
c='''from pathlib import Path
import json,sys
B=Path('/home/user/Nmsdk-experiments');O=B/'maintenance/Data4Consolidation-20261207-a1/final-host-and-support-restoration-a2';r={}
for n in('result.json','failure.json'):
 if(O/n).is_file():r[n]=json.loads((O/n).read_bytes())
print(json.dumps(r))
''';x=remote(12,c);save('tl-data4-final-host-support-acceptance-20261207.json',x)
if'result.json'in x:print('restored',[(r['host'],r['files'])for r in x['result.json']['explicit_support_sets']]);print('actual cases',[(r['host'],r['result']['restoration'].get('archive_members_verified'))for r in x['result.json']['actual_native_cases']])
else:print(json.dumps(x))
