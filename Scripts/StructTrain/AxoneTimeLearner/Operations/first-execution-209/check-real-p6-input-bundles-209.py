import hashlib,json,sys
from pathlib import Path
ctl=Path(r'C:\Projects\nmsdk-axone-control');data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
source=Path(r'C:\Projects\nmsdk-axone-sdks\0e7b1271');sys.path.insert(0,str(source))
from Scripts.StructTrain.AxoneTimeLearner import native_input_bundle as bundle
out=ctl/'real-p6-input-bundles-209-01';assert not out.exists();out.mkdir()
reg=json.loads((ctl/'first-execution-209-source-02/registration.json').read_bytes())
def read(p):return json.loads(Path(p).read_bytes())
def rec(p):
    raw=Path(p).read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
rows=[]
for case in reg['cases']:
    gate=data/'NativeChecks'/case['attempt_id'];condition=read(gate/'main-condition.json')
    dispatch=read(case['dispatch']['path']);ticket=dispatch['disk_reservation']
    inputs=condition['external_data_inputs']+[dict(name='main_capacity_ticket',**ticket)]
    inputs+=read(gate/'native-group-admission-before.json')['external_data_inputs']
    assert len(inputs)>8
    path=out/(case['attempt_id']+'.bundle.json');declaration=bundle.create(inputs,path)
    proof=bundle.verify(path,expected_rows=inputs)
    assert proof['original_sources_rechecked']and proof['packed_member_bytes_verified']
    rows.append(dict(case_id=case['case_id'],input_count=len(inputs),source_bytes=proof['total_source_bytes'],bundle=rec(path)))
value=dict(kind='axone_real_p6_input_bundle_preflight',schema_version=1,complete=True,conditions=len(rows),cases=rows,
    actual_retained_input_files_verified=True,old_group_reauthorized=False,claims_changed=False,
    models_executed=False,scope='Exact input packing only; live group and first-start admission remain separate')
(out/'result.json').write_text(json.dumps(value,indent=2)+'\n');print(json.dumps(dict(conditions=len(rows),complete=True)))
