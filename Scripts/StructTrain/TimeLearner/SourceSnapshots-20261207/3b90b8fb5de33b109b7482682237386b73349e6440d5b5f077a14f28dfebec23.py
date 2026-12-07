from pathlib import Path
import os,sys,json,hashlib,ast,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
v=json.loads(json.loads((T/'tl-cycle-Jump12-parallel-order-source-inputs-20261201-20261130.json').read_bytes())['stdout']);source=v['campaign']
gates=json.loads(json.loads((T/'tl-cycle-Jump12-parallel-orders-three-gates-20261201-20261130.json').read_bytes())['stdout'])['jobs']
first=gates['Jump12-parallel-orders-preflight-20261201']['files'];current=gates['Jump12-parallel-orders-admission-current-20261201-r2']['files']
assert first['terminal.json']['value']['execution']=='completed' and first['terminal.json']['value']['skipped']==0
assert current['terminal.json']['value']['execution']=='completed' and current['terminal.json']['value']['testsRun']==6 and current['terminal.json']['value']['skipped']==0
j='branch-rs-balanced-short16-parallel4-jump12-20261201';D=T/(j+'-controls');assert not D.exists();D.mkdir()
w=(R/'Scripts/StructTrain/TimeLearner/linux_parallel_frozen_orders.py').read_bytes();ast.parse(w,feature_version=(3,10))
assert hashlib.sha256(w).hexdigest()==current['terminal.json']['value']['tested_module_sha256'];(D/'worker.py').write_bytes(w)
q=dict(kind='timelearner_linux_parallel_frozen_orders',schema_version=1,job_id=j,unit='timelearner-'+j,base='/home/user/Nmsdk-experiments',actor=v['actor'],actor_commit=v['actor_commit'],worker_sha256=hashlib.sha256(w).hexdigest(),source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),
 sdk_source=source['sdk_source'],runtime=source['runtime'],source_manifest=source['source_manifest'],model=source['model'],source_catalogue=source['source_catalogue'],model_revision=source['model_revision'],threshold=source['threshold'],original_training_outcome=source['original_training_outcome'],predecessor_request=v['campaign_record'],predecessor_owner=v['owner'],predecessor_unit=v['request']['unit']+'.service',predecessor_invocation_id=v['unit_state']['InvocationID'],controller_memory_bytes=2*1024**3,worker_memory_bytes=2*1024**3,native_memory_bytes=1024**3,concurrency=4,maximum_wait_seconds=172800,maximum_campaign_seconds=43200,native_wall_seconds=7200,maximum_output_bytes=12*1024**3,maximum_case_output_bytes=768*1024**2,minimum_free_bytes=32*1024**3,
 design_gate_request=gates['Jump12-parallel-orders-preflight-20261201']['request'],preflight_receipts=[first['terminal.json']['record'],current['terminal.json']['record']],native_launch_rule='Finish exact previous32, verify controller and all32 Native groups closed, acquire real Main lease for14GiB total; finish first2 valid bounded cases before widening to4. No original case is repeated.')
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf-8')
print(json.dumps(control_dispatch('12',q['base'],j,D,memory=q['controller_memory_bytes'],wall=217000),ensure_ascii=False))
