"""Verify the first closed 115-case execution and retain its failed assertions."""
import contextlib,hashlib,importlib.util,io,json,os,socket,sys,xml.etree.ElementTree as ET
from pathlib import Path
from types import SimpleNamespace
assert socket.gethostname().upper()=='AQUA3060'
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
sdk=Path(r'C:\Projects\nmsdk-axone-sdks\1bbf1e8f');root='1bbf1e8f7d68eeeb8c706ec76a2c1e3f14083cf3'
attempt='arbor-local-sequence-foundations-1bbf1e8f-01';gate=data/'NativeChecks'/attempt
out=ctl/'arbor-foundation-failure-224-01';assert not out.exists();out.mkdir()
sys.dont_write_bytecode=True;sys.path.insert(0,str(sdk))
os.environ['PATH']=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd;'+os.environ.get('PATH','')
def read(p):return json.loads(Path(p).read_bytes())
def record(p):
    raw=Path(p).read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
spec=importlib.util.spec_from_file_location('arbor_failure_archive',sdk/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
pointer=data/'Seals'/attempt/'pointer.archive.json'
with contextlib.redirect_stdout(io.StringIO()):seal.verify(SimpleNamespace(data_root=data,
    archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',verify_pointer=pointer,maximum_bytes=2*1024**3,maximum_files=1000000))
owner=ctl/'arbor-local-sequence-native-221-owner-03/result.json';o=read(owner);job=o['native_owned_job']
assert o['finished']and not o['complete']and job['all_processes_closed']and not job['descendants_terminated']
assert job['execution']=='process_error'and job['returncode']==1 and job['validity']=='valid'
result=read(gate/'result.json');process=read(gate/'native-gate/process/result.json');native=read(gate/'native-gate/result.json')
assert result['complete']and not result['native_checks_passed']and result['expected_cases']==115 and result['source_commit']==root
assert process['all_processes_closed']and process['execution']=='process_error'and process['returncode']==1
assert process['runtime_provenance']=='loaded_files_captured'and process['cooperative_capture']=='completed'
assert native['validity']=='valid'and native['assertion_status']=='failed'
rows=list(ET.parse(gate/'native-gate/native.xml').iter('testcase'));assert len(rows)==115
assert all(r.get('status')=='run'and r.get('result')=='completed'and not list(r.iter('skipped'))for r in rows)
expected=read(gate/'source-protocol.json')['expected_test_ids']
assert {r.get('classname')+'.'+r.get('name')for r in rows}==set(expected)
failures=[]
for row in rows:
    errors=list(row.iter('failure'))
    if not errors:continue
    name=row.get('name');folder=gate/'native-gate/native/AxoneNativeProbe'/name
    artifacts=[record(folder/n)for n in('prepared-archive.json','before-archive.json','after-archive.json','training-binding.json')if(folder/n).exists()]
    failures.append(dict(test_id=row.get('classname')+'.'+name,messages=[f.get('message')for f in errors],retained_artifacts=artifacts))
assert len(failures)==15
proof=dict(kind='axone_arbor_closed_foundation_failure_readback',complete=True,root_commit=root,
    expected_cases=115,completed_cases=115,passed_cases=100,failed_cases=15,skipped_cases=0,
    models_executed_by_reader=False,original_failure_preserved=True,native_repeated=False,
    engineering_qualification_accepted=False,scientific_matrix_complete=False,
    loaded_runtime_captured=True,cooperative_capture_complete=True,all_owned_jobs_closed=True,
    failures=failures,evidence=[record(p)for p in(pointer,owner,gate/'native-gate/native.xml',gate/'result.json',gate/'native-gate/process/result.json')])
(out/'result.json').write_text(json.dumps(proof,indent=2)+'\n')
