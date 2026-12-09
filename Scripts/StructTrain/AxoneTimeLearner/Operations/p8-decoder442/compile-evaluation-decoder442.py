"""First two decoder TUs; retain all92 accepted438 objects and old model bodies."""
import ast
from contextlib import ExitStack
import importlib.util
import os
from pathlib import Path
import re
import socket
import subprocess
import sys
import traceback

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/686dbaf1'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'evaluation-decoder442-source-01'
OWNER = C/'evaluation-decoder442-owner-01'
OUT = D/'Reviews/evaluation-decoder442-build-01'
BASE = D/'Reviews/p8-evaluation438-build-02'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import (deploy_runtime_assets, git, read, record,
    resource_admission, run_command, save, saved_compiler_environment)
from owned_compiler_auxiliaries import compiler_auxiliary_scope
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure

TEST = 'Tests/Integration/Libraries/Test_PulseLib_AxoneArborEvaluationDecoder.cpp'
CORE = 'Core/TimeLearner/AxoneArborEvaluationDecoder.cpp'
HEADER = 'Core/TimeLearner/AxoneArborEvaluationDecoder.h'


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref, maximum=1024**2):
    assert record(ref['path']) == {k:ref[k] for k in ('bytes','sha256')}
    return read(ref['path'], maximum)


def declaration():
    own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    packet = own['packet_verification']; assert record(OWN/packet['name']) == {k:packet[k] for k in ('bytes','sha256')}
    checked = read(OWN/packet['name'])
    assert checked['complete'] and not checked['project_code_or_tests_executed'] and not checked['builds_or_models_executed']
    assert all(r['all_selected_objects_present'] and not r['alternates_or_remotes_used'] for r in checked['checks'])
    assert any(r['repository_path'] == '' and r['commit'] == own['root_commit'] and
        dict(path='Libraries/Nmsdk-PulseLib', commit=own['pulse_commit']) in r['gitlink_records'] for r in checked['checks'])
    for package in own['packs']:
        path = OWN/package['name']; assert record(path) == {k:package[k] for k in ('bytes','sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/package['repository_path']), 'index-pack', '--stdin'],
                stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0, done.stderr.decode(errors='replace')
    for row in own['files']:
        path = OWN/row['name']; assert record(path) == {k:row[k] for k in ('bytes','sha256')}
        assert path.read_bytes() == git(GIT, CACHE, 'show', row.get('source_commit',own['root_commit'])+':'+row['workspace_path'])
        if path.suffix == '.py': ast.parse(path.read_bytes(), filename=str(path))
    for module, commit in (('Bin',own['bin_commit']),('Libraries/Nmsdk-PulseLib',own['pulse_commit'])):
        assert git(GIT,CACHE,'rev-parse',own['root_commit']+':'+module).decode().strip() == commit
    assert record(OWN/'protocol.json') == own['policy_record']
    assert (OWN/'protocol.json').read_bytes() == git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])
    p = read(OWN/'protocol.json')
    assert p['kind'] == 'axone_P8_evaluation_decoder_first_codegen' and p['schema_version'] == 1
    assert p['compiler_allowed'] and p['link_allowed'] and not p['test_bodies_allowed'] and not p['models_allowed']
    assert p['new_codegen_units'] == 2 and p['compiler_auxiliary_wait_seconds'] == 1800
    assert p['limits'] == dict(memory_bytes=6*1024**3, maximum_processes=16, maximum_wall_seconds=7200)
    for name in ('qualified_compile394.py','native_test_extension.py','owned_compiler_auxiliaries.py'):
        assert record(OWN/name) == p['qualified_helpers'][name]
    return own,p


def build(own,p,state):
    helper = load('decoder442_qualified394',OWN/'qualified_compile394.py');helper.OUT = OUT
    owner, accepted = bound(p['accepted438']['owner']),bound(p['accepted438']['proof'])
    assert owner['complete'] and owner['finished'] and natural(owner['owned_job']) and accepted['complete']
    assert owner['verification'] == p['accepted438']['proof'] and accepted['new_executable_linked'] and not accepted['test_bodies_executed']
    lifecycle_owner, lifecycle = bound(p['compiler_lifecycle_qualification']['owner']),bound(p['compiler_lifecycle_qualification']['proof'])
    assert lifecycle_owner['complete'] and natural(lifecycle_owner['owned_job']) and lifecycle['complete']
    assert lifecycle_owner['verification'] == p['compiler_lifecycle_qualification']['proof']
    assert lifecycle['source_tests'] == dict(tests_run=11,failures=0,errors=0,skipped=0)
    assert git(GIT,CACHE,'diff','--name-status',accepted['producer_root'],own['root_commit'],'--','Tests/Integration').decode().splitlines() == ['A\t'+TEST]
    assert git(GIT,CACHE/'Libraries/Nmsdk-PulseLib','diff','--name-status',accepted['pulse_commit'],own['pulse_commit'],'--','Core').decode().splitlines() == ['A\t'+CORE,'A\t'+HEADER]
    initial = source_closure(SDK);assert initial['root']['head'] == p['compiled_base_root']
    assert all(initial[name]['head'] == commit for name,commit in p['compiled_submodule_heads'].items())
    admission = resource_admission(OUT)
    scope = OUT/'source';scope.mkdir()
    materialized = helper.materialize(GIT,CACHE,own['root_commit'],'Tests/Integration',scope)
    rows = helper.materialize(GIT,CACHE/'Libraries/Nmsdk-PulseLib',own['pulse_commit'],'Core',scope/'Libraries/Nmsdk-PulseLib')
    materialized.update({'Libraries/Nmsdk-PulseLib/'+key:value for key,value in rows.items()})
    for prefix in p['corpus_scopes']:
        rows = helper.materialize(GIT,CACHE/'Bin',own['bin_commit'],prefix,scope/'Bin')
        materialized.update({'Bin/'+key:value for key,value in rows.items()})
    previous = bound(p['accepted438_source_index'],8*1024**2)
    assert {name:materialized[name] for name in previous} == previous
    assert set(materialized)-set(previous) == {TEST,'Libraries/Nmsdk-PulseLib/'+CORE,'Libraries/Nmsdk-PulseLib/'+HEADER}
    save(OUT/'materialized-source.json',materialized)
    ids = [suite+'.'+case for suite,case in re.findall(r'TEST\((AxoneArborEvaluationDecoder),\s*(\w+)\)',(scope/TEST).read_text())]
    assert len(ids) == len(set(ids)) == 6 and ids == p['test_ids']
    plan = bound(p['accepted438_build_plan']);objects = list(plan['object_inputs'])
    carried = {path:record(path) for path in objects};assert len(carried) == len(objects) == 92
    assert all(carried[path] == ref for path,ref in plan['carried_object_records'].items())
    for row in accepted['compiled_objects'].values():assert record(row['object']['path']) == {k:row['object'][k] for k in ('bytes','sha256')}
    dependencies = bound(p['carried394_inputs'])['dependencies']
    assert all(record(path) == ref for path,ref in dependencies.items())
    build_dir = Path(p['build']);before_build = {str(f):record(f) for f in (build_dir/'CMakeCache.txt',build_dir/'build.ninja')}
    compiler = Path(p['compiler']);assert record(compiler) == p['compiler_record']
    selected,wanted = helper.templates(build_dir,compiler);templates = bound(p['carried394_templates'])
    assert selected == templates['commands'] and record(build_dir/'CMakeCache.txt') == templates['cache_record']
    # The qualified helper's 'native' role binds its corpus macro accounting.
    # Its source here is ONLY the new decoder test TU, never old NativeProbe.
    units = [('decoder',scope/'Libraries/Nmsdk-PulseLib'/CORE,OUT/'decoder.obj','core'),('native',scope/TEST,OUT/'decoder-tests.obj','native')]
    commands = {stem:helper.compile_arguments(selected[role],wanted[role],source,scope,obj,stem,p) for stem,source,obj,role in units}
    objects += [str(row[2]) for row in units];assert len(objects) == len(set(objects)) == 94
    runtime = OUT/'runtime';runtime.mkdir();(OUT/'link').mkdir()
    link = list(plan['link_arguments']);changes = set()
    for i,value in enumerate(link):
        if value == '--intdir='+str(BASE/'link'):link[i] = '--intdir='+str(OUT/'link');changes.add('intdir')
        elif value == '@'+str(BASE/'link-inputs.rsp'):link[i] = '@'+str(OUT/'link-inputs.rsp');changes.add('response')
        else:
            for prefix,destination in (('/out:',runtime/'Test_PulseLib_StorageComponents.exe'),('/pdb:',OUT/'extension.pdb'),('/implib:',OUT/'extension.lib')):
                if value.lower().startswith(prefix):link[i] = prefix+str(destination);changes.add(prefix)
    assert changes == {'intdir','response','/out:','/pdb:','/implib:'}
    libraries = plan['library_arguments']
    save(OUT/'build-plan.json',dict(compile_arguments=commands,link_arguments=link,object_inputs=objects,library_arguments=libraries,
        carried_object_records=carried,compiler_executed=False,old438_or394_objects_recompiled=False,models_allowed=False))
    compiled,consumed = {},{}
    with compiler_auxiliary_scope(OUT,timeout_seconds=p['compiler_auxiliary_wait_seconds']) as auxiliary:
        environment = saved_compiler_environment(p['compiler_environment_record'],compiler,OUT)
        external = [Path(path).resolve(strict=True) for path in p['external_header_roots']]
        with ExitStack() as stack:
            readers = {}
            for stem,source,obj,role in units:
                state['compiler_executed'] = True
                compiled[stem] = run_command(commands[stem],OUT,'compile-'+stem,environment,OUT)
                save(OUT/('compile-'+stem+'-result.json'),compiled[stem])
                assert compiled[stem]['returncode'] == 0 and obj.is_file(),'first_decoder_compile_failed:'+stem
                save(OUT/(stem+'-object.json'),dict(source=dict(path=str(source),**record(source)),object=dict(path=str(obj),**record(obj)),compile_result=compiled[stem],compiler=record(compiler)))
                helper.actual_headers(stem,source,scope,materialized,initial,external,stack,readers,consumed)
        save(OUT/'consumed-header-inputs.json',consumed)
        (OUT/'link-inputs.rsp').write_text(subprocess.list2cmdline(objects+libraries)+'\n',encoding='utf-8')
        linked = run_command(link,OUT,'link',environment,OUT);save(OUT/'link-result.json',linked)
        exe = runtime/'Test_PulseLib_StorageComponents.exe';assert linked['returncode'] == 0 and exe.is_file()
        save(OUT/'linked-executable.json',dict(executable=dict(path=str(exe),**record(exe)),test_bodies_executed=False));state['new_executable_linked'] = True
        deployed = deploy_runtime_assets(BASE/'runtime',runtime)
        listed = run_command([str(exe),'--gtest_list_tests','--gtest_filter='+':'.join(ids)],OUT,'linked-tests',environment,runtime)
        save(OUT/'linked-tests-result.json',listed);assert listed['returncode'] == 0
        observed,suite = [],None
        for line in (OUT/'linked-tests.stdout.log').read_text(encoding='utf-8-sig').splitlines():
            if re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*\.',line.strip()) and not line.startswith(' '):suite = line.strip()[:-1]
            elif line.startswith('  ') and re.fullmatch(r'[A-Za-z_][A-Za-z_0-9]*',line.strip()):
                assert suite is not None;observed.append(suite+'.'+line.strip())
        assert observed == ids
        save(OUT/'linked-inventory.json',dict(test_ids=observed,test_bodies_executed=False,scientific_P8_accepted=False))
    for collection in (carried,dependencies,deployed,consumed,before_build):assert all(record(path) == ref for path,ref in collection.items())
    assert all(record(scope/name) == ref for name,ref in materialized.items()) and source_closure(SDK) == initial
    assert sum(path.stat().st_size for path in OUT.rglob('*') if path.is_file()) <= p['maximum_output_bytes']
    return dict(complete=True,producer_root=own['root_commit'],pulse_commit=own['pulse_commit'],bin_commit=own['bin_commit'],
        kind='axone_P8_evaluation_decoder_first_codegen_result',compiled_base_root=p['compiled_base_root'],
        compiled_units=2,carried438_objects=92,old438_or394_objects_recompiled=False,new_executable_linked=True,
        base_sdk_unchanged=True,carried_inputs_unchanged=True,consumed_headers_rechecked=True,
        executable=dict(path=str(exe),**record(exe)),compiled_objects={stem:read(OUT/(stem+'-object.json')) for stem,_,_,_ in units},
        test_bodies_executed=False,models_executed=False,scientific_P8_accepted=False,linked_required_tests=6,
        auxiliary=auxiliary,initial_resource_admission=admission)


def worker():
    OUT.mkdir(exist_ok=False)
    state = dict(complete=False,models_executed=False,compiler_executed=False,new_executable_linked=False,scientific_P8_accepted=False)
    try:
        own,p = declaration();state.update(build(own,p,state))
    except Exception:
        state['error'] = traceback.format_exc()
        state['successful_new_codegen_must_not_be_repeated_for_metadata'] = any((OUT/(stem+'-object.json')).is_file() for stem in ('decoder','native'))
    state['finished'] = True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    assert not sys.argv[1:]
    own = read(OWN/'source.json');assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False);state = dict(complete=False,finished=False,models_executed=False,scientific_P8_accepted=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=C/'evaluation-decoder442-job-01',**read(OWN/'protocol.json')['limits']) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':raise SystemExit(main())
