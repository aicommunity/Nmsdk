"""Freeze the P4 recovery controller without starting a build or neural model."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import traceback

ROOT=Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL=Path(r'C:\Projects\nmsdk-axone-control')
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH='work/axone_timelearner/144-p4-frozen-reader-queue'
BIN_BRANCH=BRANCH
SCIENTIFIC='5c1638dd29560b806a1d551e2d5d38e741169d99'
SCIENTIFIC_BASE='696fc1a72bd6e5be97ed305c82c7c4689e32df1d'
PREVIOUS='0548ac3d8f9b0fe69f2a8c1074c4141d9baa88e2'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
POLICY='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/execution/runtime-capsule-v1.json'
FILES=[SCRIPTS+n for n in ('runtime_execution_capsule.py','test_runtime_execution_capsule.py',
    'Prepare-Server15P4FrozenReaderQueue.py','Resume-Server15MainGroupMatrix.ps1','Launch-Server15MainGroupRecovery.ps1',
    'Initialize-Server15-reference-v4.ps1','test_main_queue_inventory.py')]
FILES += [SCRIPTS+'test_p4_recovery_predecessor.py']
FILES += [POLICY,'Docs/StructTrain/AxoneTimeLearner/P4FrozenReaderQueueProtocol-20261202.ru.md']


def need(value,reason):
    if not value:raise RuntimeError(reason)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def git(repo,*args):
    p=subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],capture_output=True,timeout=120)
    need(p.returncode==0,p.stderr.decode(errors='replace')[-2500:]);return p.stdout
def pin(root,name):return git(ROOT,'ls-tree',root,name).decode().split()[2]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args();sys.dont_write_bytecode=True
    need(socket.gethostname().upper()=='AQUA3060' and re.fullmatch('[0-9a-f]{40}',a.root_commit),'p4_recovery_server_source')
    out=a.output.resolve();need(out.is_relative_to(CONTROL) and not out.exists(),'p4_recovery_fresh_namespace');out.mkdir()
    v=dict(kind='axone_main_runtime_recovery_source_qualification',schema_version=1,root_commit=a.root_commit,
        analysis_complete=False,p4_scientific_root=SCIENTIFIC,models_executed=False,cpp_compiled=False,
        unit_tests_executed_now=0,producer_sha256=sha(Path(__file__).read_bytes()))
    try:
        # Source bundles have already synchronized these exact local refs.
        git(ROOT,'merge-base','--is-ancestor',a.root_commit,'refs/heads/'+BRANCH)
        git(ROOT,'merge-base','--is-ancestor',SCIENTIFIC,'refs/remotes/origin/work/axone_timelearner/77-main-group-controller')
        bin_head=pin(a.root_commit,'Bin');source=out/'source';source.mkdir();records=[]
        for name in FILES:
            repo,head,member=(ROOT/'Bin',bin_head,name[4:])if name.startswith('Bin/')else(ROOT,a.root_commit,name)
            raw=git(repo,'show',head+':'+member);target=source/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
            if name.endswith('.py'):ast.parse(raw,filename=name)
            records.append(dict(workspace_path=name,bytes=len(raw),sha256=sha(raw)))
        need((source/SCRIPTS/'Prepare-Server15P4FrozenReaderQueue.py').read_bytes()==Path(__file__).read_bytes(),'p4_recovery_unregistered_preparer')
        # Reuse completed tests only for exactly unchanged code and policy.
        old_root='4abe34bc3fc22b230c33241d13ac98ff2c1a93a7';prior=CONTROL/'runtime-capsule-source-01'
        old=json.loads((prior/'result.json').read_bytes());log=(prior/'tests.stderr.log').read_bytes()
        need(old['analysis_complete'] is True and old['unit_tests']==17 and old['root_commit']==old_root and
            b'Ran 17 tests' in log and b'OK' in log and b'skipped='not in log,'p4_recovery_prior_capsule_tests')
        for name in (SCRIPTS+'runtime_execution_capsule.py',SCRIPTS+'test_runtime_execution_capsule.py',POLICY):
            repo,head,member=(ROOT/'Bin',pin(old_root,'Bin'),name[4:])if name.startswith('Bin/')else(ROOT,old_root,name)
            need((source/name).read_bytes()==git(repo,'show',head+':'+member),'p4_recovery_tested_capsule_changed')
        delta=git(ROOT,'diff','--name-only',PREVIOUS,SCIENTIFIC).decode().splitlines()
        expected_python={SCRIPTS+'run_main_native_group.py',SCRIPTS+'test_main_native_group.py'}
        expected_python.update(SCRIPTS+n for n in ('windows_group_coordinator.py','coordinator_memory_probe.py',
            'Prepare-Server15CoordinatorMemory.py','Seal-Server15Attempt.py'))
        need(all(n in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')or n in expected_python or n.startswith('Docs/StructTrain/AxoneTimeLearner/')for n in delta),
            'p4_recovery_scientific_code_changed')
        memory_check=CONTROL/'main-memory-wait-source-01/result.json';memory=json.loads(memory_check.read_bytes())
        need(memory['analysis_complete'] is True and memory['root_commit']==SCIENTIFIC_BASE and memory['tests_executed']==30 and
            memory['models_executed'] is False,'p4_recovery_memory_admission_not_qualified')
        for record in memory['source_records']:
            raw=git(ROOT,'show',SCIENTIFIC+':'+record['workspace_path'])
            need(len(raw)==record['bytes']and sha(raw)==record['sha256'],'p4_recovery_memory_admission_source_changed')
        v.update(memory_admission_checked=True,reused_memory_admission_tests=30,
            memory_admission_qualification_sha256=sha(memory_check.read_bytes()))
        recovery_path=CONTROL/'p4-memory-source-01/result.json';recovery=json.loads(recovery_path.read_bytes())
        need(recovery['root_commit']==SCIENTIFIC and recovery['analysis_complete'] is True and
            recovery['cpp_and_cmake_bytewise_unchanged'] is True and recovery['production_library_gitlinks_unchanged'] is True and
            recovery['all_260_conditions_and_corpora_bytewise_unchanged'] is True and
            recovery['observations']['fixed']['pointer_cache_growth']==0 and
            recovery['observations']['group']['pointer_cache_growth']==0 and
            recovery['observations']['group']['ten_workers_overlapped'] is True and
            recovery['observations']['group']['all_owned_worker_jobs_closed'] is True and
            recovery['observations']['tests']['tests_run']==22, 'P4_fixed_coordinator_not_qualified')
        admission_path=CONTROL/'p4-memory-sdk-admission-02/result.json';admitted=json.loads(admission_path.read_bytes())
        need(admitted['analysis_complete'] is True and admitted['root_commit']==SCIENTIFIC and
            admitted['existing_real_controls_reverified'] is True and admitted['models_executed'] is False and
            admitted['native_admission_cases']==9 and admitted['ten_worker_admission']['workers']==10 and
            admitted['ten_worker_admission']['windows']==99, 'P4_exact_sdk_real_controls_not_reverified')
        v.update(fixed_coordinator_qualified=True,fixed_coordinator_qualification_sha256=sha(recovery_path.read_bytes()),
            exact_sdk_admission_sha256=sha(admission_path.read_bytes()))
        trees={}
        for name in ('Libraries/Nmsdk-PulseLib','Rdk'):
            before,after=(git(ROOT/name,'rev-parse',pin(root,name)+'^{tree}').decode().strip()for root in (PREVIOUS,SCIENTIFIC))
            need(before==after,'p4_recovery_library_tree_changed:'+name);trees[name]=after
        base='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
        need(not git(ROOT/'Bin','diff','--name-only','b84b5872e3355a86a8cafa031773fd3a7b183436',pin(SCIENTIFIC,'Bin'),
            '--',base+'P4',base+'P6/main-inputs-v1').strip(),'p4_recovery_original_conditions_changed')
        prior_control=CONTROL/'control-parent-source-02/result.json';control=json.loads(prior_control.read_bytes())
        rows=[r for r in control['variants']if r['label']=='scientific']
        need(control['analysis_complete'] is True and len(rows)==1 and rows[0]['root_commit']==PREVIOUS and
            rows[0]['tests']==32 and rows[0]['actual_control_verified'] is True,'p4_recovery_control_lookup_not_qualified')
        staged=[]
        for name,path in [('Seal-Server15Attempt.py',CONTROL/'Seal-Server15Attempt-main-memory-recovery-v3.py'),
                          ('main_group_matrix_publication.py',CONTROL/'main_group_matrix_publication-main-memory-recovery-v3.py')]:
            raw=git(ROOT,'show',SCIENTIFIC+':'+SCRIPTS+name)
            if not path.exists():
                with path.open('xb')as stream:stream.write(raw)
            need(path.read_bytes()==raw,'p4_recovery_original_helper_changed')
            staged.append(dict(path=str(path),sha256=sha(raw)))
        parsed=[]
        for name in ('Resume-Server15MainGroupMatrix.ps1','Launch-Server15MainGroupRecovery.ps1','Initialize-Server15-reference-v4.ps1'):
            path=source/SCRIPTS/name
            command="$t=$null;$e=$null;[Management.Automation.Language.Parser]::ParseFile('"+str(path)+"',[ref]$t,[ref]$e)|Out-Null;if($e.Count){$e|Out-String;exit 1}"
            q=subprocess.run(['powershell.exe','-NoProfile','-Command',command],capture_output=True,timeout=30)
            need(q.returncode==0,'p4_recovery_powershell_syntax:'+q.stderr.decode(errors='replace')[-2000:]);parsed.append(name)
        artifacts=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')/'Reviews'/out.name
        need(not artifacts.exists(),'p4_recovery_fresh_test_artifacts');artifacts.mkdir()
        temporary=artifacts/'tmp';temporary.mkdir();os.environ.update(TEMP=str(temporary),TMP=str(temporary))
        test_rows=[]
        for name,count in [('test_main_queue_inventory.py',4),('test_p4_recovery_predecessor.py',16)]:
            tests=subprocess.run([sys.executable,'-I','-S','-B',str(source/SCRIPTS/name),'-v'],
                capture_output=True,timeout=240)
            (out/(name+'.stdout.log')).write_bytes(tests.stdout);(out/(name+'.stderr.log')).write_bytes(tests.stderr)
            log=tests.stderr.replace(b'\r\n',b'\n')
            need(tests.returncode==0 and ('Ran '+str(count)+' tests').encode() in log and b'\nOK\n' in log and b'skipped'not in log.lower(),
                'p4_recovery_actual_powershell_checks_failed:'+name)
            test_rows.append(dict(module=name,tests=count,stderr_sha256=sha(tests.stderr)))
        # These are genuine live records. Unit closure fixtures above are not
        # presented as an already closed seven-day controller or a full P6.
        data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
        p6=CONTROL/'lineage-evaluation-v5-matrix-control-02'
        launch_path=p6/'launch.json'
        need(sha(launch_path.read_bytes())=='338c65695d323422b2f6b7c5febcc5715e46002c99e39d7d6a1cc8e724e0614e',
             'p4_recovery_exact_P6_launch')
        producer=source/SCRIPTS/'Resume-Server15MainGroupMatrix.ps1'
        script=("$ErrorActionPreference='Stop';$t=$null;$e=$null;$a=[Management.Automation.Language.Parser]::ParseFile('"+
            str(producer)+"',[ref]$t,[ref]$e);if($e.Count){exit 9};"+
            "foreach($name in @('Test-IntegerValue','Assert-P6PredecessorRecords')){"+
            "$f=$a.Find({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq $name},$true);"+
            "if(!$f){exit 9};. ([scriptblock]::Create($f.Extent.Text))};"+
            "$l=Get-Content -LiteralPath '"+str(launch_path)+"' -Raw|ConvertFrom-Json;"+
            "$s=Get-Content -LiteralPath '"+str(p6/'state.json')+"' -Raw|ConvertFrom-Json;"+
            "Assert-P6PredecessorRecords $l $s '41f4f1c4632c520791c84e19d747b8e751b0d879';"+
            "$p=Get-CimInstance Win32_Process -Filter \"ProcessId=$($l.process_id)\";"+
            "if(!$p -or $p.CreationDate.ToUniversalTime().ToString('o') -ne $l.process_creation_utc){throw 'P6 live owner mismatch'};"+
            "if($s.finished -ne $false -or $s.complete -ne $false){throw 'Actual incomplete P6 expected'};"+
            "$old=Get-Content -LiteralPath '"+str(CONTROL/'main-group-matrix-control-07/state.json')+"' -Raw|ConvertFrom-Json;"+
            "if($old.finished -ne $true -or $old.complete -ne $false -or $old.training_matrix_complete -ne $false){throw 'P4-07 not unused terminal'};"+
            "@{actual_P6_live_records_accepted=$true;P4_07_closed_unused=$true;full_P6_admitted=$false;models_executed=$false}|ConvertTo-Json -Compress")
        checked=subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',script],capture_output=True,timeout=60)
        (out/'actual-predecessor.stdout.log').write_bytes(checked.stdout);(out/'actual-predecessor.stderr.log').write_bytes(checked.stderr)
        need(checked.returncode==0,'p4_recovery_actual_live_predecessor_probe:'+checked.stderr.decode(errors='replace')[-2000:])
        external=[]
        for name in ('p6_frozen_reader_bootstrap.py','Resume-Server15P6FrozenMatrix.py',
                     'Own-Server15P6FrozenMatrix.py','Launch-Server15P6FrozenMatrix.ps1'):
            path=CONTROL/'p6-frozen-matrix-recovery-producers-03'/name
            raw=git(ROOT,'show','510ccec28cb7fbec7bc2ae39b91b5077d85a4923:'+SCRIPTS+name)
            need(path.read_bytes()==raw,'p4_recovery_actual_P6_producer_changed')
            external.append(dict(path=str(path),bytes=len(raw),sha256=sha(raw)))
        need(all((source/r['workspace_path']).stat().st_size==r['bytes']and sha((source/r['workspace_path']).read_bytes())==r['sha256']for r in records),
            'p4_recovery_qualification_source_changed')
        v.update(analysis_complete=True,main_p4_recovery_scripts_checked=True,p4_scientific_modules={n:pin(SCIENTIFIC,n)for n in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')},
            production_library_trees=trees,scientific_delta_paths=delta,original_p4_conditions_unchanged=True,
            reused_capsule_tests=17,prior_capsule_qualification_sha256=sha((prior/'result.json').read_bytes()),
            reused_control_lookup_tests=32,prior_control_qualification_sha256=sha(prior_control.read_bytes()),
            original_p4_staged_helpers=staged,powershell_parsed=parsed,parsed_python=5,source_records=records,
            unit_tests_executed_now=20,queue_tests=test_rows,actual_live_predecessor_check=json.loads(checked.stdout.decode('utf-8-sig')),
            external_p6_recovery_records=external,p6_recovery_entry_record=next(row for row in external if row['path'].endswith('Resume-Server15P6FrozenMatrix.py')),
            queue_inventory_guard_checked=True,source_branch=BRANCH,bin_source_branch=BIN_BRANCH)
    except Exception:v['error']=traceback.format_exc()
    (out/'result.json').write_text(json.dumps(v,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:v.get(k)for k in ('analysis_complete','reused_capsule_tests','reused_control_lookup_tests','error')}))
    return 0 if v['analysis_complete']else 1


if __name__=='__main__':raise SystemExit(main())
