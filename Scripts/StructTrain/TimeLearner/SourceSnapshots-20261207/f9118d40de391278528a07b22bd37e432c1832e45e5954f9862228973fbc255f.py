from pathlib import Path
from datetime import datetime,timezone
import ctypes as C,ctypes.wintypes as W,json,os,re,sys
from xml.etree import ElementTree as ET
b=Path('C:/Projects/TimeLearnerWorker');source=b/'source-measured-count-native-win-a2';o=b/'jobs/windows-measured-count-native114-a2'
sys.path.insert(0,str(source));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_process import _Windows
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
out=dict(observed_utc=datetime.now(timezone.utc).isoformat(),job=o.name)
for n in ('terminal.json','gate-result.json','exception.json','native-gate/process/result.json'):
 p=o/n
 if p.exists():out[n]=json.loads(p.read_bytes());out[n+'-record']=file_record(p)
p=o/'native-gate/process/owned-process.json'
if p.exists():
 saved=json.loads(p.read_bytes());api=_Windows();k=C.WinDLL('kernel32',use_last_error=True)
 k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE
 h=k.OpenProcess(0x101000,False,saved['pid'])
 if h:
  try:
   actual=api.identity(h);out['actual_native']=dict(pid=saved['pid'],running=api.running(h),
    matching=actual['creation_filetime']==saved['creation_filetime'] and os.path.samefile(actual['executable'],saved['executable']),identity=actual,job_name=saved['job_name'])
  finally:api.close(h)
 else:out['actual_native']=dict(pid=saved['pid'],running=False,error=C.get_last_error(),job_name=saved['job_name'])
p=o/'native-gate/process/stdout.log'
if p.exists():
 text=p.read_text(errors='replace');lines=text.splitlines()
 out['test_progress']=dict(run_lines=sum(s.startswith('[ RUN      ]') for s in lines),
  ok_lines=sum(s.startswith('[       OK ]') for s in lines),
  failed_lines=[s for s in lines if s.startswith('[  FAILED  ]')],
  selected_tail=[s for s in lines if re.match(r'^\[ *(RUN|OK|FAILED)',s)][-12:])
p=o/'native-gate/native.xml'
if p.exists():
 ids=json.loads((b/'controls/measured-count-native114-win-a2/cohort.json').read_bytes())['expected_test_ids']
 out['actual_JUnit_audit']=audit_junit(p,ids);out['JUnit_record']=file_record(p)
 out['measured_count_cases']=[dict(c.attrib,failures=[s.text for s in c.findall('failure')]) for c in ET.parse(p).iter('testcase') if c.get('classname')=='NativeMeasuredCount']
root=o/'native-gate/native-composite/measured-count'
if root.exists():out['measured_count_materialized_files']=sum(1 for p in root.rglob('*') if p.is_file())
q=b/'controls/windows-measured-count-sdk-build-queue-a3';queue={}
for n in ('queue-state.json','owner.json','queue-terminal.json','queue-exception.json','previous-native-closure.json'):
 p=q/n
 if p.exists():queue[n]=json.loads(p.read_bytes())
if 'owner.json' in queue:
 saved=queue['owner.json'];api=_Windows();k=C.WinDLL('kernel32',use_last_error=True)
 k.OpenProcess.argtypes=[W.DWORD,W.BOOL,W.DWORD];k.OpenProcess.restype=W.HANDLE
 h=k.OpenProcess(0x101000,False,saved['pid'])
 if h:
  try:
   actual=api.identity(h);queue['actual_owner']=dict(pid=saved['pid'],running=api.running(h),
    matching=actual['creation_filetime']==saved['creation_filetime'] and os.path.samefile(actual['executable'],saved['executable']),identity=actual)
  finally:api.close(h)
 else:queue['actual_owner']=dict(pid=saved['pid'],running=False,error=C.get_last_error())
out['corrected_sdk_queue']=queue
print(json.dumps(out))
