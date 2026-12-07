from pathlib import Path
import os,sys,json
T=Path(os.environ['TEMP']).resolve();sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
s=r'''
from pathlib import Path
import json,hashlib,datetime
from xml.etree import ElementTree as ET
B=Path(BASE);O=B/'jobs'/JOB;C=B/'controls'/JOB;q=json.loads((C/'request.json').read_bytes())
def rec(p):
 b=p.read_bytes();return {'path':str(p),'size':len(b),'sha256':hashlib.sha256(b).hexdigest()}
t=json.loads((O/'terminal.json').read_bytes());r=json.loads((O/'native-gate/process/result.json').read_bytes());assert t['execution']=='completed' and t['all_processes_closed'] and r['all_processes_closed'] and r['cooperative_capture']=='completed'
p=O/'native-gate/native.xml';root=ET.fromstring(p.read_bytes());cases=[]
for c in root.iter('testcase'):
 name=c.attrib['classname']+'.'+c.attrib['name'];assert not c.findall('failure') and not c.findall('error') and not c.findall('skipped');assert c.attrib.get('status')=='run' and c.attrib.get('result','completed')=='completed'
 cases.append({'ID':name,'seconds':float(c.attrib['time']),'value_param':c.attrib.get('value_param')})
assert len(cases)==len({c['ID']for c in cases})==len(q['expected_test_ids']) and {c['ID']for c in cases}==set(q['expected_test_ids'])
assert rec(p)==t['junit']
d={'UTC':datetime.datetime.now(datetime.timezone.utc).isoformat(),'job':JOB,'request':rec(C/'request.json'),'terminal':{'record':rec(O/'terminal.json'),'value':t},'junit':rec(p),'cases':cases,'process':{'record':rec(O/'native-gate/process/result.json'),'value':r},'skipped':0,'failed':0,'observed':len(cases),'new_Train':False}
if (O/'python-reader.json').is_file():d['python_reader']={'record':rec(O/'python-reader.json'),'value':json.loads((O/'python-reader.json').read_bytes())}
print(json.dumps(d))
'''
results={}
for ip,B,job,py in [('8','D:/Projects/TimeLearnerWorker','win8-finite-lifecycle-transfer15-20261202-r2','C:/Python313/python.exe -X utf8'),('14','C:/Projects/TimeLearnerWorker','win14-physical-snapshot-r6-native18-20261202-r3','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe -X utf8')]:
 script=s.replace('BASE',repr(B)).replace('JOB',repr(job));results[ip]=remote('audit-closed-finite-native-'+ip+'-20261202',ip,script,py=py,timeout=45)
 print(json.dumps({'host':ip,'tests':results[ip]['observed'],'skipped':0,'failed':0,'wall_seconds':results[ip]['process']['value']['wall_seconds']},ensure_ascii=False))
(T/'tl-audit-closed-finite-native-20261202.json').write_text(json.dumps(results,ensure_ascii=False,indent=2)+'\n','utf8')
D=Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Docs/StructTrain/TimeLearner')
p=D/'FiniteRemainingNativeChecks-20261202.json';d=json.loads(p.read_bytes());d['closed_native_acceptance']=results;d['new_native_results_accepted']=True;d['artifact_archive_publication_complete']=False;p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
p=D/'PhysicalSnapshotNativeGate-20261202.json';d=json.loads(p.read_bytes());d['Windows14_build_followup']['independent_closed_native_acceptance_20261202']=dict(declaration=json.loads((T/'tl-finite-native-acceptance-repaired-14-20261202-dispatch.json').read_bytes())['launch'],audit='FiniteRemainingNativeChecks-20261202.json',native=results['14'],original_build_outcome_unchanged=True,scientific_worker_admitted=False);p.write_text(json.dumps(d,ensure_ascii=False,indent=2,allow_nan=False)+'\n','utf8')
