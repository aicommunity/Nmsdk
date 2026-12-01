"""Freeze and qualify durable service groups on .15, without neuron models."""
from __future__ import annotations
import argparse
import ast
from contextlib import redirect_stdout
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import traceback
from types import SimpleNamespace

ROOT = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
DATA = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH = 'work/axone_timelearner/56-persistent-group-coordinator'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
PROTOCOL = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/group-execution-source-v1/coordinator-qualification.json'
NATIVE_PROTOCOL = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/group-execution-source-v1/native-admission-qualification.json'
OWN = [SCRIPTS+n for n in ('windows_group_reservation.py','windows_group_coordinator.py','windows_group_probe.py',
    'test_windows_group_coordinator.py','Prepare-Server15GroupCoordinatorSource.py','windows_owned_worker.py',
    'windows_worker_probe.py','test_windows_owned_worker.py','group_resource_plan.py','test_group_resource_plan.py',
    'Seal-Server15Attempt.py')]+['Docs/StructTrain/AxoneTimeLearner/GroupCoordinatorProtocol.ru.md',PROTOCOL]


def need(value, reason):
    if not value: raise RuntimeError(reason)


def encoded(value): return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


def record(path):
    raw = Path(path).read_bytes()
    return {'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}


def git(repo, *args, payload=None):
    env = dict(os.environ,GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
               GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false')
    result = subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],
                            capture_output=True,input=payload,env=env,timeout=300)
    need(result.returncode == 0,'coordinator_source_git:'+result.stderr.decode(errors='replace')[-2000:])
    return result.stdout


def inventory(source):
    return [{'workspace_path':p.relative_to(source).as_posix(),**{k:v for k,v in record(p).items() if k != 'path'}}
            for p in sorted(source.rglob('*')) if p.is_file()]


def module(path,name):
    spec = importlib.util.spec_from_file_location(name,path); value = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(value); return value


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root-commit',required=True); parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--qualification-output',type=Path,required=True)
    parser.add_argument('--native-group-admission',action='store_true',help='Add metadata/kernel slot checks; never run native models.')
    parser.add_argument('--native-group-control',action='store_true',help='Prepare bounded real-control configs; still execute no models.')
    parser.add_argument('--ten-workers',action='store_true',help='Qualify ten real service workers and prepare eleven neural controls.')
    args = parser.parse_args(); sys.dont_write_bytecode = True
    if args.ten_workers:args.native_group_control=True
    if args.native_group_control: args.native_group_admission=True
    branch = 'work/axone_timelearner/57-native-group-admission' if args.native_group_admission else BRANCH
    if args.native_group_control: branch='work/axone_timelearner/58-native-group-control'
    if args.ten_workers:branch='work/axone_timelearner/74-ten-worker-control'
    own = list(OWN)
    if args.native_group_admission:
        own += [SCRIPTS+n for n in ('native_group_admission.py','native_group_probe.py','test_native_group_admission.py',
                                    'Run-Server15NativeGate.py')]
        own += [NATIVE_PROTOCOL,'Docs/StructTrain/AxoneTimeLearner/NativeGroupAdmissionProtocol.ru.md']
    if args.native_group_control:
        own += [SCRIPTS+n for n in ('native_group_control_gate.py','native_group_control_source.py',
            'main_capacity.py','main_execution_budget.py',
            'test_native_group_control_gate.py','run_native_group_control_slot.py','Run-Server15NativeGroupControl.py',
            'Analyze-Server15NativeGroupControl.py','Analyze-Server15LocalFeedbackM4Control.py',
            'Validate-Server15NativeGroupControl.ps1','Launch-Server15NativeGroupControl.ps1')]
        own += ['Docs/StructTrain/AxoneTimeLearner/NativeGroupControlProtocol.ru.md',
                'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P5/native-group-control-source-v1/plan.json']
    if args.ten_workers:
        own += [SCRIPTS+'test_ten_worker_group.py','Docs/StructTrain/AxoneTimeLearner/TenWorkerExecutionProtocol.ru.md',
            'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P5/native-group-ten-control-source-v1/plan.json']
    need(socket.gethostname().upper() == 'AQUA3060' and re.fullmatch('[0-9a-f]{40}',args.root_commit),
         'coordinator_source_server_and_commit')
    out = args.output.resolve(); primary = args.qualification_output.resolve()
    need(out.is_relative_to(CONTROL) and not out.exists() and primary.is_relative_to(DATA/'Experiments') and
         not primary.exists(),'coordinator_source_fresh_outputs')
    out.mkdir(); source = out/'source'; source.mkdir()
    summary = {'kind':'axone_group_coordinator_source_preparation','schema_version':1,'source_preparation_complete':False,
        'root_commit':args.root_commit,'models_executed':False,'native_build_started':False,
        'group_execution_accepted':False,'production_native_worker_lock_touched':False,
        'producer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    result = {'kind':'axone_windows_group_coordinator_qualification','schema_version':1,'analysis_complete':False,
        'root_commit':args.root_commit,'models_executed':False,'group_execution_accepted':False,
        'auxiliary_preparer_process_closure_captured':False,'test_groups':[]}
    if args.native_group_admission:
        result.update(kind='axone_native_group_admission_qualification',native_runtime_executed=False,
                      runtime_metadata_fixture_is_fake=True)
    if args.native_group_control: result['kind']='axone_native_group_control_source_qualification'
    seal = None
    try:
        git(ROOT,'fetch','--quiet','--no-recurse-submodules','origin',branch)
        git(ROOT,'merge-base','--is-ancestor',args.root_commit,'origin/'+branch)
        bin_head = git(ROOT,'ls-tree',args.root_commit,'Bin').decode().split()[2]
        git(ROOT/'Bin','fetch','--quiet','--no-recurse-submodules','origin',branch)
        supporting = [n for n in git(ROOT,'ls-tree','-r','--name-only',args.root_commit,
                                   'Scripts/StructTrain/TimeLearner').decode().splitlines() if n.endswith('.py')]
        names = sorted(set(own+supporting))
        for repo,head,selected in ((ROOT,args.root_commit,[n for n in names if not n.startswith('Bin/')]),
                                   (ROOT/'Bin',bin_head,[n for n in names if n.startswith('Bin/')])):
            raw = git(repo,'cat-file','--batch',payload=''.join(head+':'+(n[4:] if repo != ROOT else n)+'\n'
                      for n in selected).encode()); offset = 0
            for name in selected:
                end = raw.index(b'\n',offset); header = raw[offset:end].split()
                need(len(header) == 3 and header[1] == b'blob','coordinator_source_blob_missing')
                size = int(header[2]); content = raw[end+1:end+1+size]; offset = end+size+2
                need(len(content) == size and raw[offset-1:offset] == b'\n','coordinator_source_truncated')
                if name.endswith('.py'): ast.parse(content,filename=name)
                path = source/name; path.parent.mkdir(parents=True,exist_ok=True); path.write_bytes(content)
        need((source/SCRIPTS/'Prepare-Server15GroupCoordinatorSource.py').read_bytes() == Path(__file__).read_bytes(),
             'coordinator_source_unregistered_preparer')
        before = inventory(source); sys.path.insert(0,str(source)); sys.path.insert(0,str(source/SCRIPTS))
        seal = module(source/SCRIPTS/'Seal-Server15Attempt.py','coordinator_source_sealer')
        seal.root_identity(DATA,'7d37d9df-beda-4bdd-9cc2-7068e364f154')
        primary.mkdir(); (primary/'source-inventory.json').write_bytes(encoded(before))
        for name in own:
            destination = primary/'producer'/name; destination.parent.mkdir(parents=True,exist_ok=True)
            destination.write_bytes((source/name).read_bytes())
        declaration = json.loads((source/PROTOCOL).read_bytes())
        tests = module(source/SCRIPTS/'test_windows_group_coordinator.py','coordinator_declared_tests')
        actual_methods = sorted(n for n in dir(tests.WindowsGroupCoordinator) if n.startswith('test_'))
        need(actual_methods == sorted(declaration['expected_test_methods']) and len(actual_methods) == 12 and
             declaration['runtime_execution_allowed'] is False,'coordinator_exact_test_inventory')
        coordinator_root = primary/'coordinator-fixtures'; coordinator_root.mkdir()
        worker_root = primary/'owned-worker-regression-fixtures'; worker_root.mkdir()
        environment = dict(os.environ,AXONE_GROUP_COORDINATOR_TEST_ROOT=str(coordinator_root),
                           AXONE_OWNED_WORKER_TEST_ROOT=str(worker_root))
        if args.ten_workers:
            ten_root=primary/'ten-worker-fixtures';ten_root.mkdir();environment['AXONE_TEN_WORKER_TEST_ROOT']=str(ten_root)
        suites = [('coordinator','test_windows_group_coordinator.py',12),
                  ('owned_worker','test_windows_owned_worker.py',15 if args.native_group_admission else 11),
                  ('resource_plan','test_group_resource_plan.py',18)]
        native_root = None
        if args.native_group_admission:
            native_declaration = json.loads((source/NATIVE_PROTOCOL).read_bytes())
            native_tests = module(source/SCRIPTS/'test_native_group_admission.py','native_group_declared_tests')
            native_methods = sorted(n for n in dir(native_tests.NativeGroupAdmission) if n.startswith('test_'))
            need(native_methods == sorted(native_declaration['expected_test_methods']) and len(native_methods) == 10 and
                 native_declaration['runtime_execution_allowed'] is False and
                 native_declaration['runtime_metadata_fixture_is_fake'] is True,'native_group_exact_test_inventory')
            native_root = primary/'native-fixtures'; native_root.mkdir()
            environment['AXONE_NATIVE_GROUP_ADMISSION_TEST_ROOT'] = str(native_root)
            suites.append(('native_admission','test_native_group_admission.py',10))
        if args.native_group_control:
            control_data=primary/'control-data-fixtures'; control_data.mkdir()
            control_capacity=out/'control-capacity-fixtures'; control_capacity.mkdir()
            environment.update(AXONE_NATIVE_CONTROL_DATA_TEST_ROOT=str(control_data),
                               AXONE_NATIVE_CONTROL_CAPACITY_TEST_ROOT=str(control_capacity))
            suites.append(('control_quota','test_native_group_control_gate.py',6))
        if args.ten_workers:suites.append(('ten_workers','test_ten_worker_group.py',10))
        for label,filename,expected in suites:
            run = subprocess.run([sys.executable,'-I','-S','-B',str(source/SCRIPTS/filename),'-v'],
                stdout=subprocess.PIPE,stderr=subprocess.PIPE,env=environment,timeout=180,
                creationflags=subprocess.CREATE_NO_WINDOW)
            stdout = primary/(label+'.stdout.log'); stderr = primary/(label+'.stderr.log')
            stdout.write_bytes(run.stdout); stderr.write_bytes(run.stderr)
            count = re.search(rb'Ran (\d+) tests',run.stderr)
            observed = int(count[1]) if count is not None else None
            result['test_groups'].append({'id':label,'expected':expected,'observed':observed,'returncode':run.returncode,
                'passed':run.returncode == 0 and observed == expected and b'skipped=' not in run.stderr,
                'stdout':record(stdout),'stderr':record(stderr)})
        need(inventory(source) == before,'coordinator_source_namespace_changed')
        need(all(t['passed'] for t in result['test_groups']),'coordinator_or_regression_suite_failed_see_primary_logs')
        ledgers = list(coordinator_root.rglob('ledger.json'))
        need(len(ledgers) == 12 and not list(coordinator_root.rglob('*.group-active.json')),'coordinator_fixture_registry_inventory')
        allocations = [a for p in ledgers for a in json.loads(p.read_bytes())['allocations']]
        if native_root is not None:
            native_ledgers = list(native_root.rglob('ledger.json'))
            need(len(native_ledgers) == 10 and not list(native_root.rglob('*.group-active.json')),
                 'native_group_fixture_registry_inventory')
            allocations += [a for p in native_ledgers for a in json.loads(p.read_bytes())['allocations']]
            result['native_admission_registries'] = len(native_ledgers)
        need(all(a['state'] == 'closed' for a in allocations),'coordinator_fixture_reservation_still_held')
        if args.ten_workers:
            observed=json.loads((ten_root/'ten-overlap/observed-ten-worker-closure.json').read_bytes())
            need(observed['all_workers_completed'] is True and observed['all_owned_worker_jobs_closed'] is True and
                len(observed['workers'])==10,'ten_worker_actual_service_closure')
            result.update(actual_simultaneous_service_workers=10,ten_service_worker_proof=record(ten_root/'ten-overlap/observed-ten-worker-closure.json'),
                ten_neural_workers_executed=False)
        if args.native_group_control:
            syntax=primary/'parse-powershell.ps1'
            syntax.write_text("param([string]$Path)\n$tokens=$null;$errors=$null\n"+
                "[Management.Automation.Language.Parser]::ParseFile($Path,[ref]$tokens,[ref]$errors)|Out-Null\n"+
                "if($errors.Count){$errors|ForEach-Object {$_.Message};exit 1}\nexit 0\n",encoding='utf-8')
            checked=[]
            for name in ('Validate-Server15NativeGroupControl.ps1','Launch-Server15NativeGroupControl.ps1'):
                parsed=subprocess.run(['powershell.exe','-NoProfile','-ExecutionPolicy','Bypass','-File',str(syntax),
                    str(source/SCRIPTS/name)],capture_output=True,timeout=60)
                (primary/(name+'.parse.stdout.log')).write_bytes(parsed.stdout)
                (primary/(name+'.parse.stderr.log')).write_bytes(parsed.stderr)
                need(parsed.returncode==0,'native_control_powershell_syntax:'+name); checked.append(name)
            generator=module(source/SCRIPTS/'native_group_control_source.py','Scripts.StructTrain.AxoneTimeLearner.native_control_source_generator')
            generated=generator.generate(ROOT,args.root_commit,DATA,out/'generated',git,own,ten_workers=args.ten_workers)
            repeated=generator.generate(ROOT,args.root_commit,DATA,out/'repeat',git,own,ten_workers=args.ten_workers)
            need(generated==repeated,'native_control_generation_metadata_repeat')
            need(all((out/'generated'/r['workspace_path']).read_bytes()==(out/'repeat'/r['workspace_path']).read_bytes()
                     for r in generated['generated']),'native_control_generation_bytes_repeat')
            result.update(control_source_generation=generated,powershell_syntax_checked=checked,
                          real_native_control_executed=False)
        result.update(analysis_complete=True,total_tests=sum(s[2] for s in suites),coordinator_registries=len(ledgers),closed_groups=len(allocations),
            declared_job_slots=sum(len(json.loads((Path(a['manifest']['path'])).read_bytes())['workers']) for a in allocations),
            source_files=len(before),source_inventory=record(primary/'source-inventory.json'),bin_commit=bin_head)
    except Exception:
        result['error'] = traceback.format_exc()
    if primary.exists():
        (primary/'result.json').write_bytes(encoded(result))
        if seal is not None:
            try:
                namespace = SimpleNamespace(data_root=DATA,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',
                    attempt=primary,role='analysis',seal_id=primary.name,maximum_bytes=256*1024**2,maximum_files=10000)
                with redirect_stdout(io.StringIO()):
                    seal.seal(namespace); pointer = DATA/'Seals'/primary.name/'pointer.archive.json'
                    seal.verify(SimpleNamespace(data_root=DATA,archive_id=namespace.archive_id,
                        verify_pointer=pointer,maximum_bytes=namespace.maximum_bytes,maximum_files=namespace.maximum_files))
                summary.update(archive_pointer=record(pointer),archive_readback_verified=True)
            except Exception: summary['archive_error'] = traceback.format_exc()
    summary.update(source_preparation_complete=result['analysis_complete'] and summary.get('archive_readback_verified') is True,
        process_result=result,source_records=[r for r in inventory(source) if r['workspace_path'] in own or
            r['workspace_path'] == 'Scripts/StructTrain/TimeLearner/windows_process.py'])
    (out/'result.json').write_bytes(encoded(summary))
    print(json.dumps({k:summary.get(k) for k in ('source_preparation_complete','group_execution_accepted','archive_error')})+
          '\n'+json.dumps({k:result.get(k) for k in ('total_tests','coordinator_registries','closed_groups','error')}))
    return 0 if summary['source_preparation_complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
