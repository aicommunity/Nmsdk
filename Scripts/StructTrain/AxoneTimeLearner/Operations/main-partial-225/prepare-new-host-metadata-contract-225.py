"""Server source checks and an immutable peer CPP33 contract after real admission."""
import argparse,ast,hashlib,json,re,socket,subprocess,sys,time,traceback
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--producer-root',required=True);p.add_argument('--producer-sha256',required=True);a=p.parse_args()
assert socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.producer_root)
CTL=Path(r'C:\Projects\nmsdk-axone-control');SOURCE=CTL/'host-metadata225-source'
EXCHANGE=Path(r'E:\Nmsdk-AxoneTimeLearner-Exchange');out=CTL/'host-metadata225-preparation-02'
assert not out.exists();out.mkdir();state=dict(kind='axone_new_host_metadata_contract_preparation',finished=False,complete=False,models_executed=False)
def read(p):return json.loads(Path(p).read_bytes())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def save():(out/'result.json').write_text(json.dumps(state,indent=2)+'\n')
save()
try:
    producer=SOURCE/'Run-AxoneHostMetadataWorker.py';assert sha(producer)==a.producer_sha256
    for path in SOURCE.glob('*.py'):ast.parse(path.read_bytes(),filename=str(path))
    q=subprocess.run([sys.executable,'-I','-S','-B',str(SOURCE/'test_host_metadata_seal.py')],capture_output=True,creationflags=0x08000000)
    (out/'tests.stdout.log').write_bytes(q.stdout);(out/'tests.stderr.log').write_bytes(q.stderr)
    assert q.returncode==0 and b'Ran 8 tests' in q.stderr and b'OK' in q.stderr
    state.update(source_syntax_checked=True,seal_scope_tests_passed=8,phase='waiting_for_real_cpp33_transport');save()
    deadline=time.monotonic()+9*3600
    while True:
        value=read(CTL/'new-host-runtime-package-225-02/result.json')
        if value['finished']:break
        assert time.monotonic()<deadline,'own_cpp33_transport_wait_limit';time.sleep(5)
    assert value['complete'] and not value['scientific_execution_authorized']
    transport=EXCHANGE/'Runtime/b80d969b-01/transport.json';t=read(transport)
    assert t['preparation_complete'] and t['compiled_root_commit']=='b80d969ba8fdd93227673bb6a48047aa28b70c42'
    target=EXCHANGE/'Control/cpp-host-metadata-225-01';assert not target.exists();target.mkdir(parents=True)
    contract=dict(kind='axone_host_worker_cpp33_contract',schema_version=1,compiled_root_commit=t['compiled_root_commit'],
        producer_root_commit=a.producer_root,producer=dict(workspace_path='Scripts/StructTrain/AxoneTimeLearner/'+producer.name,
        bytes=producer.stat().st_size,sha256=sha(producer)),runtime_transport_sha256=sha(transport),
        admission_manifest_sha256=t['admission_manifest_sha256'],maximum_wall_seconds=600,memory_bytes=2*1024**3,
        models_executed_by_checks=False,scientific_execution_authorized=False,expected_cases=33)
    with(target/'contract.json').open('x')as f:json.dump(contract,f,indent=2);f.write('\n')
    shutil_source={p.name:sha(p)for p in SOURCE.glob('*.py')}
    state.update(complete=True,contract=str(target/'contract.json'),producer_root_commit=a.producer_root,source_hashes=shutil_source)
except Exception:state['error']=traceback.format_exc()
state['finished']=True;save();raise SystemExit(0 if state['complete']else 1)
