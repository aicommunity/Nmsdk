from pathlib import Path
import os,sys,json,hashlib,ast,subprocess
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');sys.path.insert(0,str(T));from tl_remote_api_20261130 import control_dispatch
gate=json.loads(json.loads((T/'tl-cycle-Jump12-cohort-recovery-gate-r4-20261201-20261130.json').read_bytes())['stdout']);f=gate['files'];test=f['tests.json']['value']
assert test['testsRun']==test['expected_tests']==9 and test['errors']==test['failures']==test['skipped']==0
assert f['failure.json']['value']['reason']=='''AttributeError("'dict' object has no attribute 'testsRun'")'''
assert 'MainPID=0'in gate['state'];cases=f['verified-completed-cases.json']['value']['cases'];assert set(cases)=={'reset-0','reset-1'}
old='branch-rs-balanced-short16-parallel4-jump12-20261201';j=old+'-r2';D=T/(j+'-controls');assert not D.exists();D.mkdir()
w=(R/'Scripts/StructTrain/TimeLearner/linux_parallel_frozen_orders.py').read_bytes();ast.parse(w,feature_version=(3,10));assert hashlib.sha256(w).hexdigest()==test['tested_module_sha256'];(D/'worker.py').write_bytes(w)
q=json.loads((T/(old+'-controls')/'request.json').read_bytes());q.update(schema_version=2,job_id=j,unit='timelearner-'+j,worker_sha256=hashlib.sha256(w).hexdigest(),source_root_commit=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip(),completed_case_reuse=cases,
 preflight_receipts=[f['tests.json']['record'],f['verified-completed-cases.json']['record']],
 preserved_metadata_wrapper_failure=f['failure.json']['record'],
 recovery_scope='Both original Native cases completed. Reset0 original pipeline passed; reset1 raw Native passed and its interrupted Python postprocessing was completed separately through production auditors. Original failed controller and all original bytes retained. Gate9 tests and both actual full case audits passed; its final receipt failed from local result-name shadowing, retained explicitly. New coordinator independently revalidates every reused case before any further Native.',
 native_launch_rule='Reuse two verified completed cases without Native repetition. Finish the next two newly executed valid cases before widening to four; execute only the remaining fourteen conditions.')
(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf-8');print(json.dumps(control_dispatch('12',q['base'],j,D,memory=q['controller_memory_bytes'],wall=217000),ensure_ascii=False))
