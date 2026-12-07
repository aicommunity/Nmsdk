from pathlib import Path
import json,sys,datetime
b=Path('C:/Projects/TimeLearnerWorker');actor=b/'source-two-sweep-recognition-worker-win-aq6';sys.path.insert(0,str(actor));sys.dont_write_bytecode=True
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live,task
api,k=_kernel();name='windows-DATA3-sdk43-native-dh15';out=b/'jobs'/name
r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),task=task('TimeLearner-'+name),files={},owners=[])
for n in ['terminal.json','exception.json','gate-result.json','native-gate/result.json','native-gate/native-gate.json','runtime.json']:
    p=out/n
    if p.is_file():
        d=json.loads(p.read_bytes())
        if n=='runtime.json':d={key:d[key]for key in ('runtime_fingerprint','executable','source_closure')}
        r['files'][n]=d
for p in out.rglob('owned-process.json'):
    d=json.loads(p.read_bytes());r['owners'].append(dict(path=str(p),owner=d,live=live(api,k,d)))
for n in ['native-gate/process/stdout.log','native-gate/process/stderr.log']:
    p=out/n
    if p.exists():
        with p.open('rb')as f:f.seek(max(0,p.stat().st_size-2500));r[n]=dict(bytes=p.stat().st_size,tail=f.read().decode(errors='replace'))
p=out/'native-gate/native.xml'
if p.exists():
    import xml.etree.ElementTree as ET
    try:
        t=ET.parse(p).getroot();cases=list(t.iter('testcase'));r['native_xml']=dict(attributes=t.attrib,cases=len(cases),failed=[(x.attrib.get('classname'),x.attrib.get('name'))for x in cases if list(x.findall('failure'))or list(x.findall('error'))],skipped=sum(bool(x.findall('skipped'))for x in cases))
    except ET.ParseError as e:r['native_xml']=dict(partial=True,reason=str(e))
print(json.dumps(r))
