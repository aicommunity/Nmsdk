"""Qualify, prepare and compile a separate startup-corrected SDK; run no models."""
import ast
import ctypes
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import threading
import time
import traceback
from pathlib import Path

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
BASE = Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
OWN = C / 'feedback-sdk333-source-01'
OUT = C / 'feedback-sdk333-owner-01'
BRANCH = 'work/axone_timelearner/333-feedback-reference-full-sdk'
ACCEPTED = '682f5fe10c25a500310b86c56677635539b81295'
PULSE = 'a4ea9b145a6b2c2e69aa45d251c915b26b06f4b4'
PROTOCOL = 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-feedback-first-reference-full-sdk-v1.json'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ['PATH'] = str(GIT.parent) + os.pathsep + os.environ.get('PATH', '')
os.environ['GIT_NO_LAZY_FETCH'] = '1'
sys.path.insert(0, str(BASE))
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.windows_process import _Windows, exited_process_times
from Scripts.StructTrain.AxoneTimeLearner.node_group_control import memory
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def small(path):
    assert 0 < Path(path).stat().st_size <= 1024**2
    return json.loads(Path(path).read_bytes())


def record(path):
    path = Path(path)
    with path.open('rb') as stream:
        return dict(bytes=path.stat().st_size, sha256=hashlib.file_digest(stream, 'sha256').hexdigest())


def save(path, value):
    raw = (json.dumps(value, indent=2) + '\n').encode()
    assert len(raw) <= 1024**2
    path.write_bytes(raw)


def git(repo, *args):
    return subprocess.check_output([str(GIT), '-c', 'gc.auto=0', '-c', 'maintenance.auto=false',
                                    '-C', str(repo), *args], creationflags=0x08000000)


def natural(job):
    return job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and job['all_processes_closed'] and not job['descendants_terminated']


def references():
    return {name: source_closure(BASE.parent / name) for name in ('2d04abb4', '4429c5d8', '3fad7436', '732244a2', 'ce7def2e', 'b80d969b', 'd23db61e', '686dbaf1')}


def cpp(root):
    result = {}
    pulse = git(CACHE, 'rev-parse', root + ':Libraries/Nmsdk-PulseLib').decode().strip()
    assert pulse == PULSE
    for repo, commit, scope, prefix in ((CACHE, root, 'Tests/Integration', ''),
                                      (CACHE / 'Libraries/Nmsdk-PulseLib', pulse, 'Core', 'Libraries/Nmsdk-PulseLib/')):
        for row in git(repo, 'ls-tree', '-r', '-z', commit, '--', scope).split(b'\0'):
            if not row:
                continue
            meta, name = row.split(b'\t', 1)
            mode, kind, oid = meta.decode().split()
            assert mode in ('100644', '100755') and kind == 'blob'
            result[prefix + name.decode()] = (str(repo), oid)
    assert len(result) == 619
    return result


def document(config, path):
    raw = git(CACHE / 'Bin', 'show', config['bin_commit'] + ':' + path)
    assert 0 < len(raw) <= 1024**2
    return json.loads(raw)


def protocol(config):
    value=document(config,PROTOCOL)
    assert value['kind']=='axone_feedback_first_reference_full_sdk_protocol' and value['schema_version']==1
    assert not value['runtime_execution_allowed'] and not value['models_executed'] and not value['full_P8_accepted']
    assert value['accepted_source_root']==ACCEPTED and value['accepted_pulse']==PULSE
    assert value['accepted_CPP_namespace_files']==619 and value['required_linked_inventory_count']==351
    assert value['targeted_gain_count']==7 and value['compiler_jobs']==2
    assert value['limits']==dict(source_memory_bytes=2*1024**3,source_processes=16,source_wall_seconds=1800,
        prepare_memory_bytes=3*1024**3,prepare_processes=64,prepare_wall_seconds=14400,
        build_memory_bytes=8*1024**3,build_processes=64,build_wall_seconds=21600,
        minimum_available_physical_bytes=12*1024**3,minimum_free_source_disk_bytes=40*1024**3,
        minimum_free_data_disk_bytes=64*1024**3,auxiliary_natural_exit_wait_seconds=1800)
    assert value['old195_or216_whole_retry_allowed'] is False
    return value


def inventory(config):
    p=protocol(config);sources=p['inventory_sources']
    retained=document(config,sources['retained296'])['expected_test_ids']
    banks=document(config,sources['bank_controls12'])['conditions']
    startup=document(config,sources['startup'])
    readiness=document(config,sources['readiness']);recognition=document(config,sources['recognition'])
    suite='AxoneArborInterleavedTrainingCheck.'
    old=set(retained)|{row['native_test_id'] for row in banks}|{suite+name for name in startup['new_native_tests']}
    assert len(old)==306
    capture={'AxoneArborRecognitionCaptureCheck.'+name for name in recognition['fixed_M2_fixture_names']}
    for span in (25,50,100,200,480):
        for mode in ('ns','rs'):
            capture.add(recognition['parameter_M4_suite']+'.'+recognition['parameter_M4_test']+f'/span{span}_{mode}_r2_relative')
    base=old|capture|{suite+name for name in readiness['new_fixture_names']}
    assert len(capture)==34 and len(base)==344
    gains=document(config,sources['feedback_first_reference'])
    targeted=gains['expected_test_ids'];assert len(targeted)==len(set(targeted))==7 and gains['gains']==[0,.005,.02,.05,.1,.2,.5]
    assert not gains['runtime_execution_allowed'] and gains['potential_units']=='arbitrary_model_units'
    text=git(CACHE,'show',config['compiled_root']+':Tests/Integration/Support/AxoneFeedbackFeasibilityChecks.inc').decode()
    names=[a+'.'+b for a,b in re.findall(r'TEST_F\((\w+),\s*(\w+)\)',text)]
    assert names==targeted and not base&set(targeted)
    required=base|set(targeted);assert len(required)==351
    return sorted(required),sorted(targeted)


def matches_source(physical, raw, name):
    text = Path(name).suffix.lower() in ('.h', '.hpp', '.c', '.cpp', '.inc', '.py', '.ps1', '.xml', '.json', '.txt', '.cmake', '.md', '.props', '.vcxproj', '.filters', '.rc', '.in', '.ui')
    return physical == raw or (text and b'\0' not in physical[:8000] and physical.replace(b'\r\n', b'\n') == raw.replace(b'\r\n', b'\n'))


def accepted(config,sdk=None):
    root=config['compiled_root'];assert re.fullmatch('[0-9a-f]{40}',root) and root==config['producer_root']
    assert git(CACHE,'rev-parse',root).decode().strip()==root
    assert git(CACHE,'rev-parse',root+':Bin').decode().strip()==config['bin_commit']
    protocol(config)
    path=D/'Reviews/feedback329-source-01/verification.json';proof=small(path)
    assert record(path)==dict(bytes=49582,sha256='6ce7a7b8cba3dab9d9b7d547efed2fb436a2ae870dddbb27629f3e1bdd64c52e')
    assert proof['producer_root']==ACCEPTED and proof['declared_conditions']==7 and proof['all_eight_sdks_unchanged']
    assert proof['models_executed'] is proof['native_tests_executed'] is proof['object_files_emitted'] is proof['runtime_linked'] is False
    unit=proof['syntax'];assert unit['returncode']==0 and unit['workspace_path']=='Tests/Integration/Libraries/Test_PulseLib_AxoneManagedTraining.cpp'
    source=path.parent/'source'
    for row in proof['source_records']:
        assert record(source/row['workspace_path'])=={key:row[key] for key in ('bytes','sha256')}
    assert record(source/unit['workspace_path'])==unit['source']
    assert record(Path(unit['compiler']['path']))=={key:unit['compiler'][key] for key in ('bytes','sha256')}
    owner_path=C/'feedback329-owner-01/result.json';owner=small(owner_path)
    assert record(owner_path)==dict(bytes=1214,sha256='3da47db74207567f9efec1384202e831350dbe30527f7072dc7a45a45e6116c2')
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
    assert owner['owned_job']['process_times']['creation_filetime']=='134411263109649826'
    witness=dict(kind='axone_feedback_syntax_evidence_for_new_full_build',source_root=ACCEPTED,
        proof_record=record(path),zero_return_units=1,original_source_owner_accepted=True,
        original_source_owner_record=record(owner_path),native_execution_attested=False)
    (Path.cwd()/'source-syntax-evidence-snapshot.json').write_bytes(path.read_bytes())
    save(Path.cwd()/'source-syntax-witness.json',witness)
    namespace=cpp(root);assert namespace==cpp(ACCEPTED)
    assert git(CACHE,'rev-parse',root+':Rdk').decode().strip()=='d59225a760d62de3ebb5843a0355e8130d6d0dc0'
    required,targeted=inventory(config);assert proof['fixture_ids']==document(config,protocol(config)['inventory_sources']['feedback_first_reference'])['expected_test_ids']
    if sdk is not None:
        for name,(repo,oid) in namespace.items():
            raw=git(repo,'cat-file','blob',oid);physical=winio(sdk/name).read_bytes()
            assert matches_source(physical,raw,name),name
        assert source_closure(sdk)['root']['head']==root
    return namespace


def winio(path):
    path=Path(path);name=str(path.absolute())
    prefix=chr(92)*2+'?'+chr(92)
    return Path(name if name.startswith(prefix) else prefix+name)



def import_packs(config):
    for package in config['packs']:
        path = C / package['name']
        assert record(path) == {k: package[k] for k in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE / package['repository_path']), 'index-pack', '--stdin'],
                                  stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0


def qualify():
    config = small(OWN / 'source.json')
    state = dict(kind='axone_feedback_reference_sdk333_source_preflight', finished=False, complete=False, models_executed=False,
                 compiler_started=False, SDK_prepared=False)
    try:
        before = references()
        import_packs(config)
        assert git(CACHE, 'show', config['producer_root'] + ':' + config['workspace_path']) == Path(__file__).read_bytes()
        ast.parse(Path(__file__).read_bytes())
        namespace = accepted(config)
        required, targeted = inventory(config)
        prior = small(C / 'shared-m4-sdk282-source-01/source.json')
        assert len(prior['missing_checkout_files']) == 48
        for row in prior['missing_checkout_files']:
            head = config['compiled_root'] if not row['repository'] else git(CACHE, 'rev-parse', config['compiled_root'] + ':' + row['repository']).decode().strip()
            raw = git(CACHE / row['repository'], 'show', head + ':' + row['path'])
            assert raw
        profile = 'Scripts/StructTrain/AxoneTimeLearner/Build-Server15.ps1'
        assert matches_source((BASE / profile).read_bytes(), git(CACHE, 'show', config['compiled_root'] + ':' + profile), profile)
        checked = subprocess.run(['powershell.exe', '-NoProfile', '-Command',
            "$t=$null;$e=$null;$null=[Management.Automation.Language.Parser]::ParseFile('" + str(BASE / profile) + "',[ref]$t,[ref]$e);if($e.Count){exit 1}"],
            capture_output=True, creationflags=0x08000000)
        assert checked.returncode == 0
        assert memory()['available_physical_bytes'] >= 12*1024**3
        assert shutil.disk_usage('C:/').free >= 40*1024**3 and shutil.disk_usage(D).free >= 64*1024**3
        assert references() == before
        state.update(complete=True, compiled_root=config['compiled_root'], cpp_namespace_files=len(namespace),
                     required_linked_inventory_count=len(required), targeted_native_count=len(targeted),
                     expected_test_ids=required, targeted_native_test_ids=targeted, old_checkout_paths_verified=48,
                     all_eight_reference_sources_unchanged=True, build_profile_exactly_retained=True)
    except Exception:
        state['complete'] = False
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(Path.cwd() / 'verification.json', state)
    return 0 if state['complete'] else 1


def prepare():
    config = small(OWN / 'source.json')
    sdk = BASE.parent / config['compiled_root'][:8]
    state = dict(kind='axone_feedback_reference_sdk333_preparation', finished=False, complete=False, models_executed=False)
    try:
        before = references()
        assert small(D / 'Reviews/feedback-sdk333-qualify-01/verification.json')['complete']
        import_packs(config)
        assert git(CACHE, 'show', config['producer_root'] + ':' + config['workspace_path']) == Path(__file__).read_bytes()
        ast.parse(Path(__file__).read_bytes())
        accepted(config)
        prior = small(C / 'shared-m4-sdk282-source-01/source.json')
        assert not sdk.exists() and shutil.disk_usage('C:/').free >= 40 * 1024**3 and shutil.disk_usage(D).free >= 64 * 1024**3
        repositories = []
        for row in prior['repositories']:
            path = row['path']
            head = config['compiled_root'] if not path else git(CACHE, 'rev-parse', config['compiled_root'] + ':' + path).decode().strip()
            if path == 'Libraries/Nmsdk-PulseLib':
                assert head == PULSE
            elif path not in ('', 'Bin'):
                assert head == row['head']
            repositories.append(dict(path=path, head=head, repo=row['repo']))
            bare = C / 'arbor-source-refresh-transport-01' / (row['repo'] + '.git')
            for package in config['packs']:
                if package['repository_path'] != path:
                    continue
                with (C / package['name']).open('rb') as stream:
                    result = subprocess.run([str(GIT), '--git-dir', str(bare), 'index-pack', '--stdin'], stdin=stream,
                                            capture_output=True, creationflags=0x08000000)
                assert result.returncode == 0
            ref = 'refs/heads/' + BRANCH
            subprocess.run([str(GIT), '--git-dir', str(bare), 'update-ref', ref, head, '0' * 40], check=True, creationflags=0x08000000)
            subprocess.run([str(GIT), '-c', 'gc.auto=0', '-C', str(CACHE / path), 'fetch', '--no-recurse-submodules',
                            str(bare), ref + ':refs/remotes/origin/' + BRANCH], check=True, creationflags=0x08000000)
        initializer = C / 'p4-frozen-reader-queue-source-01/source/Scripts/StructTrain/AxoneTimeLearner/Initialize-Server15-reference-v4.ps1'
        assert record(initializer)['sha256'] == '5e63a0f9a1e5d90fbffc2099ace2306acacea778d614a826c9ba797c5a1b7b14'
        args = ['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(initializer),
                '-RootCommit', config['compiled_root'], '-RootBranch', BRANCH, '-ModuleWorkBranch', BRANCH,
                '-CloneRoot', str(sdk), '-ReferenceRoot', r'C:\Projects\nmsdk-axone-sdks\686dbaf1',
                '-EvidenceRoot', str(D / ('Setup/prepare-axone-feedback-reference-' + config['compiled_root'][:8] + '-01')), '-ExpectedVolumeSerial', 'CC129017']
        done = subprocess.run(args, creationflags=0x08000000)
        assert done.returncode == 0
        initialized = small(D / ('Setup/prepare-axone-feedback-reference-' + config['compiled_root'][:8] + '-01/initialization.json'))
        assert initialized['completed'] and initialized['root_commit'] == config['compiled_root']
        accepted(config, sdk)
        heads = {r['path']: r['head'] for r in repositories}
        for row in prior['missing_checkout_files']:
            raw = git(CACHE / row['repository'], 'show', heads[row['repository']] + ':' + row['path'])
            physical = winio(sdk / row['repository'] / row['path']).read_bytes()
            assert matches_source(physical, raw, row['path'])
        assert references() == before
        state.update(complete=True, sdk=str(sdk), compiled_root=config['compiled_root'], repositories=repositories,
                     cpp_namespace_files=619, restored_paths_checked=len(prior['missing_checkout_files']), reference_sources=before)
    except Exception:
        state['complete'] = False
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(Path.cwd() / 'verification.json', state)
    return 0 if state['complete'] else 1


def build():
    config = small(OWN / 'source.json')
    root, short = config['compiled_root'], config['compiled_root'][:8]
    sdk = BASE.parent / short
    output = OUT / 'build-controller'
    output.mkdir(exist_ok=False)
    state = dict(kind='axone_feedback_reference_sdk333_full_build', finished=False, complete=False, models_executed=False,
                 physical_tests_executed=0, full_sdk_compiled=False, compiled_root=root)
    try:
        before = source_closure(sdk)
        old_sources = references()
        accepted(config, sdk)
        build_root = Path(r'C:\Projects\nmsdk-axone-builds') / (short + '-axone-feedback-reference-release-01')
        runtime = D / 'Runtime' / (short + '-axone-feedback-reference-release-01')
        evidence = D / 'Builds' / ('build-axone-feedback-reference-' + short + '-01')
        assert all(not p.exists() for p in (build_root, runtime, evidence))
        assert memory()['available_physical_bytes'] >= 12 * 1024**3
        settings = dict(Action='all', VcpkgRoot=r'C:\Projects\vcpkg-5cad', QtRoot=r'C:\Qt\5.15.2\msvc2019_64',
                        CMakeExecutable=r'C:\Qt\Tools\CMake_64\bin\cmake.exe', NinjaExecutable=r'C:\Qt\Tools\Ninja\ninja.exe',
                        BuildRoot=str(build_root), RuntimeRoot=str(runtime), DependencyRoot=r'C:\Projects\nmsdk-axone-deps\v143-5cad-localqt-tests',
                        EvidenceRoot=str(evidence), PythonExecutable=sys.executable, Jobs=2,
                        PreflightTargets=[
                                          'Tests/Integration/Libraries/CMakeFiles/Test_PulseLib_StorageComponents.dir/Test_PulseLib_AxoneManagedTraining.cpp.obj'],
                        Targets=['NeuroModelerConsole', 'Test_PulseLib_StorageComponents'])
        p = protocol(config)
        assert settings['PreflightTargets'] == p['preflight_targets'] and settings['Targets'] == p['full_targets'] and settings['Jobs'] == p['compiler_jobs']
        settings_path = output / 'settings.json'
        save(settings_path, settings)
        wrapper = output / 'invoke-build.ps1'
        wrapper.write_text("$ErrorActionPreference='Stop'\n$settings=@{}\n$p=[IO.File]::ReadAllText('" + str(settings_path) +
                           "')|ConvertFrom-Json\nforeach($v in $p.PSObject.Properties){$settings[$v.Name]=$v.Value}\n& '" +
                           str(sdk / 'Scripts/StructTrain/AxoneTimeLearner/Build-Server15.ps1') + "' @settings\nif($LASTEXITCODE){exit $LASTEXITCODE}\n")
        check = "$t=$null;$e=$null;$null=[Management.Automation.Language.Parser]::ParseFile('" + str(wrapper) + "',[ref]$t,[ref]$e);if($e.Count){exit 1}"
        assert subprocess.run(['powershell.exe', '-NoProfile', '-Command', check], creationflags=0x08000000).returncode == 0
        state.update(phase='first_full_build', build_root=str(build_root), runtime_root=str(runtime), evidence_root=str(evidence), source_before=before)
        save(output / 'result.json', state)
        done = subprocess.run(['powershell.exe', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(wrapper)], creationflags=0x08000000)
        state['build_profile_returncode'] = done.returncode
        assert done.returncode == 0 and source_closure(sdk) == before
        result = small(evidence / 'build-result.json')
        assert result['completed'] and result['error'] is None and all(result[k] == 0 for k in ('configure_exit', 'build_exit', 'deployment_exit'))
        assert [r['target'] for r in result['preflight_exits']] == settings['PreflightTargets'] and all(r['exit_code'] == 0 for r in result['preflight_exits'])
        exe = runtime / 'Test_PulseLib_StorageComponents.exe'
        done = subprocess.run([str(exe), '--gtest_list_tests'], cwd=runtime, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0 and len(done.stdout) <= 2 * 1024**2
        (output / 'native-inventory.stdout.log').write_bytes(done.stdout)
        ids, suite = set(), None
        for line in done.stdout.decode(errors='replace').splitlines():
            if line and not line.startswith(' ') and line.split('#', 1)[0].strip().endswith('.'):
                suite = line.split('#', 1)[0].strip()[:-1]
            elif suite and line.startswith('  ') and line.strip():
                ids.add(suite + '.' + line.strip().split()[0])
        required, targeted = inventory(config)
        assert len(required) == 351 and set(required) <= ids and set(targeted) <= ids
        assert source_closure(sdk) == before
        state.update(complete=True, full_sdk_compiled=True, required_linked_inventory=351, targeted_native_count=7,
                     targeted_native_test_ids=targeted, first_reference_conditions=7,
                     phase='waiting_for_compiler_auxiliary_natural_exit')
        save(output / 'result.json', state)
        wait_own_auxiliaries(p['limits']['auxiliary_natural_exit_wait_seconds'], state, output)
        assert source_closure(sdk) == before and references() == old_sources
        state['all_eight_reference_sources_unchanged'] = True
        state['phase'] = 'runtime_artifact_admission_targeted_native_and_science_still_required'
    except Exception:
        state['complete'] = False
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(output / 'result.json', state)
    return 0 if state['complete'] else 1


def members(api, job, state):
    for attempt in range(100):
        try:
            return api.pids(job)
        except RuntimeError as error:
            if 'incomplete_windows_job_membership' not in str(error):
                raise
            state['strict_membership_requeries'] = state.get('strict_membership_requeries', 0) + 1
            if attempt == 99:
                raise
            time.sleep(.05)


def wait_own_auxiliaries(seconds, state, output):
    api = _Windows()
    kernel = ctypes.WinDLL('kernel32', use_last_error=True)
    opening = kernel.OpenJobObjectW
    opening.argtypes, opening.restype = [api.W.DWORD, api.W.BOOL, api.W.LPCWSTR], api.W.HANDLE
    request = small(Path.cwd() / 'request.json')
    handle = opening(4, False, request['job_name'])
    assert handle and request['memory_bytes'] == 8*1024**3 and request['maximum_processes'] == 64
    try:
        deadline = time.monotonic() + seconds
        while True:
            remaining = [pid for pid in members(api, handle, state) if pid != os.getpid()]
            if not remaining or time.monotonic() >= deadline:
                state['auxiliaries_at_build_worker_exit'] = remaining
                state['auxiliary_natural_exit_wait_completed'] = not remaining
                save(output / 'result.json', state)
                break
            time.sleep(2)
    finally:
        api.close(handle)


def observe(owned, stop):
    state = dict(kind='axone_feedback_reference_sdk333_query_only_auxiliaries', finished=False, complete=False, auxiliaries=[], strict_membership_requeries=0)
    path = OUT / 'auxiliary-observer.json'
    api, handles, job = _Windows(), {}, None
    try:
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        opening = kernel.OpenJobObjectW
        opening.argtypes, opening.restype = [api.W.DWORD, api.W.BOOL, api.W.LPCWSTR], api.W.HANDLE
        process_open = kernel.OpenProcess
        process_open.argtypes, process_open.restype = [api.W.DWORD, api.W.BOOL, api.W.DWORD], api.W.HANDLE
        job = opening(4, False, owned.name)
        assert job
        toolset = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Tools\MSVC\14.40.33807\bin')
        images = [Path(r'C:\Windows\System32\conhost.exe')] + [p for name in ('vctip.exe', 'mspdbsrv.exe') for p in toolset.rglob(name)]
        while not stop.is_set():
            for pid in members(api, job, state):
                handle = process_open(0x101000, False, pid)
                if not handle:
                    continue
                keep = False
                try:
                    identity = api.identity(handle)
                    key = (pid, identity['creation_filetime'])
                    image = Path(identity['executable'])
                    if key in handles or not any(os.path.samefile(image, p) for p in images):
                        continue
                    belongs = api.W.BOOL()
                    api.check(api.in_job(handle, job, ctypes.byref(belongs)))
                    assert belongs.value
                    handles[key], keep = handle, True
                    state['auxiliaries'].append(dict(pid=pid, **identity, image_record=record(image), job_membership_verified=True, query_handle_retained=True))
                    save(path, state)
                except OSError:
                    pass
                finally:
                    if not keep:
                        api.close(handle)
            stop.wait(.5)
        assert not members(api, job, state)
        for row in state['auxiliaries']:
            handle = handles[(row['pid'], row['creation_filetime'])]
            assert not api.running(handle)
            row['same_handle_exit_times'] = exited_process_times(api, handle)
            assert row['same_handle_exit_times']['creation_filetime'] == row['creation_filetime']
            assert record(row['executable']) == row['image_record']
        state['complete'] = True
    except Exception:
        state['complete'] = False
        state['error'] = traceback.format_exc()
    finally:
        for handle in handles.values():
            api.close(handle)
        if job:
            api.close(job)
        state['finished'] = True
        save(path, state)


def main():
    if sys.argv[1:] == ['--qualify']:
        return qualify()
    if sys.argv[1:] == ['--prepare']:
        return prepare()
    if sys.argv[1:] == ['--build']:
        return build()
    assert not sys.argv[1:] and not OUT.exists()
    config = small(OWN / 'source.json')
    assert record(__file__) == config['entry_record']
    ast.parse(Path(__file__).read_bytes())
    OUT.mkdir()
    state = dict(kind='axone_feedback_reference_sdk333_full_owner', finished=False, complete=False, models_executed=False, phase='source_preflight')
    save(OUT / 'result.json', state)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--qualify'],
                         output=D / 'Reviews/feedback-sdk333-qualify-01', memory_bytes=2 * 1024**3,
                         maximum_processes=16, maximum_wall_seconds=1800) as owned:
            job = owned.wait()
        state['qualification_owned_job'] = job
        state['qualification'] = small(D / 'Reviews/feedback-sdk333-qualify-01/verification.json')
        assert natural(job) and state['qualification']['complete']
        state['phase'] = 'preparing_new_SDK'
        save(OUT / 'result.json', state)
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--prepare'],
                         output=D / 'Reviews/feedback-sdk333-prepare-01', memory_bytes=3 * 1024**3,
                         maximum_processes=64, maximum_wall_seconds=14400) as owned:
            job = owned.wait()
        state['preparation_owned_job'] = job
        state['preparation'] = small(D / 'Reviews/feedback-sdk333-prepare-01/verification.json')
        assert natural(job) and state['preparation']['complete']
        assert memory()['available_physical_bytes'] >= 12 * 1024**3
        state['phase'] = 'first_full_build'
        save(OUT / 'result.json', state)
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--build'],
                         output=D / 'Reviews/feedback-sdk333-build-01', memory_bytes=8 * 1024**3,
                         maximum_processes=64, maximum_wall_seconds=21600) as owned:
            stop = threading.Event()
            observer = threading.Thread(target=observe, args=(owned, stop), daemon=True)
            observer.start()
            try:
                job = owned.wait()
            finally:
                stop.set()
                observer.join(20)
        state['build_owned_job'] = job
        state['build_result'] = small(OUT / 'build-controller/result.json')
        state['auxiliary_observer'] = small(OUT / 'auxiliary-observer.json')
        assert natural(job) and state['build_result']['complete'] and state['auxiliary_observer']['complete']
        state.update(complete=True, phase='targeted_native_and_science_still_required')
    except Exception:
        state['complete'] = False
        state['error'] = traceback.format_exc()
    state['finished'] = True
    save(OUT / 'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':
    raise SystemExit(main())
