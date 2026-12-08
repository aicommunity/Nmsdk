"""Qualify the new P7 parent route on all ten actual graphs; no model calls."""
import ast
import ctypes
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback
import unittest

assert socket.gethostname().upper() == 'AQUA3060'
sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = Path(r'C:\Projects\nmsdk-axone-sdks\686dbaf1')
CACHE = Path(r'C:\Projects\nmsdk-axone-timelearner')
OWN = C/'postcal-binding367-source-01'
SOURCE = OWN/'source'
AX = SOURCE/'Scripts/StructTrain/AxoneTimeLearner'
OUT = D/'Reviews/postcal-binding367-source-01'
OWNER = C/'postcal-binding367-owner-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH', ''), GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0',
                  AXONE_READER_SOURCE_ROOT=str(SOURCE))
sys.path[:0] = [str(AX), str(SOURCE), str(SDK)]
from native_test_extension import record, read, save, git
from Scripts.StructTrain.TimeLearner.runtime import source_closure
from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0
            and job['all_processes_closed'] and not job['descendants_terminated'])


def tree(repo, commit):
    values = {}
    for row in git(GIT, repo, 'ls-tree', '-r', '-z', commit).split(b'\0'):
        if not row: continue
        metadata, name = row.split(b'\t', 1)
        mode, kind, oid = metadata.split()
        if kind == b'blob': values[name.decode()] = oid.decode()
    return values


def declaration():
    own = read(OWN/'source.json')
    assert record(__file__) == own['entry_record']
    for row in own['packs']:
        path = OWN/row['name']
        assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
        with path.open('rb') as stream:
            done = subprocess.run([str(GIT), '-C', str(CACHE/row['repository_path']), 'index-pack', '--stdin'],
                                  stdin=stream, capture_output=True, creationflags=0x08000000)
        assert done.returncode == 0
    assert git(GIT, CACHE, 'rev-parse', own['root_commit']+':Bin').decode().strip() == own['bin_commit']
    assert git(GIT, CACHE, 'show', own['root_commit']+':'+own['workspace_path']) == Path(__file__).read_bytes()
    for repo, commit, rows in ((CACHE, own['root_commit'], own['files']), (CACHE/'Bin', own['bin_commit'], own['bin_files'])):
        expected = tree(repo, commit)
        for row in rows:
            path = OWN/row['name'];raw = path.read_bytes()
            assert record(path) == {key: row[key] for key in ('bytes', 'sha256')}
            assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest() == expected[row['workspace_path']]
            if path.suffix == '.py': ast.parse(raw)
    policy = read(OWN/'protocol.json')
    assert policy['kind'] == 'axone_retained_postcal_p7_binding_source_protocol' and policy['schema_version'] == 1
    assert policy['model_execution_allowed'] is False and policy['full_P7_accepted'] is False
    assert policy['actual_parent_count'] == 10 and policy['expected_cpp_refusals'] == 18
    assert policy['limits'] == dict(memory_bytes=3*1024**3, maximum_processes=16, maximum_wall_seconds=1800)
    return own, policy


def compile_probe():
    profile_path = D/'Reviews/native-extension361-build-04/compiler-environment.json'
    assert record(profile_path) == dict(bytes=5491, sha256='42102501fd126c2dd46b8b41c1aa526a87047c94f9621ec77bfa4dc82a8a6f14')
    profile = read(profile_path)
    assert profile['kind'] == 'axone_compiler_environment_paths'
    allowed = {'PATH','INCLUDE','LIB','LIBPATH','VCINSTALLDIR','VSINSTALLDIR','VCTOOLSINSTALLDIR','VCTOOLSVERSION',
               'WINDOWSSDKDIR','WINDOWSSDKVERSION','UNIVERSALCRTSDKDIR','UCRTVERSION','VSCMD_ARG_TGT_ARCH'}
    variables = profile['variables']
    assert set(variables) <= allowed and variables['VCTOOLSVERSION'].startswith('14.40.33807')
    assert variables['VSCMD_ARG_TGT_ARCH'] == 'x64'
    inputs = read(D/'Reviews/native-extension361-build-04/build-inputs.json')
    compiler = Path(inputs['compiler']['path'])
    assert record(compiler) == {key: inputs['compiler'][key] for key in ('bytes', 'sha256')}
    assert Path(variables['VCTOOLSINSTALLDIR'])/'bin/Hostx64/x64/cl.exe' == compiler or os.path.samefile(
        Path(variables['VCTOOLSINSTALLDIR'])/'bin/Hostx64/x64/cl.exe', compiler)
    environment = dict(os.environ, **variables, VSCMD_SKIP_SENDTELEMETRY='1')
    for key in ('CL','_CL_','LINK'): environment.pop(key, None)
    qt = Path(r'C:\Qt\5.15.2\msvc2019_64')
    environment['PATH'] = str(qt/'bin')+';'+environment['PATH']
    build = OUT/'cpp';build.mkdir();exe = build/'postcal-p7-probe.exe'
    arguments = [str(compiler), '/nologo', '/std:c++20', '/EHsc', '/O2', '/MD', '/DNDEBUG', '/DQT_CORE_LIB', '/DQT_NO_DEBUG',
        '/I'+str(qt/'include'), '/I'+str(qt/'include/QtCore'), '/I'+str(SOURCE/'Tests/Integration/Support'),
        str(SOURCE/'Tests/Integration/Support/AxoneRetainedPostCalP7Probe.cpp'), '/Fo'+str(build/'probe.obj'), '/Fe'+str(exe),
        '/link', '/LIBPATH:'+str(qt/'lib'), 'Qt5Core.lib']
    with (build/'compile.stdout.log').open('xb') as stdout, (build/'compile.stderr.log').open('xb') as stderr:
        done = subprocess.run(arguments, stdout=stdout, stderr=stderr, cwd=build, env=environment,
                              timeout=300, creationflags=0x08000000)
    assert done.returncode == 0, 'new_header_metadata_probe_compilation_failed'
    save(build/'compiler-profile.json', dict(saved_environment=dict(path=str(profile_path), **record(profile_path)),
        compiler=dict(path=str(compiler), **record(compiler)), qt_link_library=dict(path=str(qt/'lib/Qt5Core.lib'), **record(qt/'lib/Qt5Core.lib')),
        environment_bootstrap_executed=False, vcvars_executed=False, vcpkg_executed=False))
    return exe, qt, environment


def worker():
    OUT.mkdir(exist_ok=False)
    result = dict(kind='axone_retained_postcal_p7_binding_source_qualification', complete=False,
        models_executed=False, model_calculate_calls=0, training_performed=False, calibration_performed=False,
        cold_native_repeated=False, full_P7_accepted=False, global_accounted_catalog_supplied=False)
    try:
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        kernel.GetCurrentProcess.restype = ctypes.c_void_p
        kernel.SetPriorityClass.argtypes = [ctypes.c_void_p, ctypes.c_uint32]
        assert kernel.SetPriorityClass(kernel.GetCurrentProcess(), 0x4000)
        own, policy = declaration();before = source_closure(SDK)
        suite = unittest.TestSuite()
        counts = {}
        for name in policy['python_suites']:
            module = importlib.import_module(name)
            assert Path(module.__file__).resolve().is_relative_to(AX)
            tests = unittest.defaultTestLoader.loadTestsFromModule(module)
            counts[name] = tests.countTestCases();assert counts[name] > 0;suite.addTests(tests)
        stream = io.StringIO();tested = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
        (OUT/'source-tests.log').write_bytes(stream.getvalue().encode())
        result['python_tests'] = dict(tests_run=tested.testsRun, declared=sum(counts.values()), suites=counts,
            failures=len(tested.failures), errors=len(tested.errors), skipped=len(tested.skipped))
        assert tested.testsRun == sum(counts.values()) and not tested.failures and not tested.errors and not tested.skipped
        import retained_postcal_p7_parent as parent
        import bind_robustness_batches as bindings
        import retained_postcal_import as imported
        assert Path(parent.__file__).resolve().is_relative_to(AX)
        seal = importlib.import_module('importlib.util')
        spec = seal.spec_from_file_location('postcal_binding367_archive', AX/'Seal-Server15Attempt.py')
        adapter = seal.module_from_spec(spec);spec.loader.exec_module(adapter)
        inputs = bindings.source_inputs(SOURCE)
        capsules = OUT/'capsules';capsules.mkdir();rows=[]
        state_root = SOURCE/'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/retained-postcal-parent-states-v1'
        original_policy = imported.read(parent.POLICY['path'])
        for ordinal, name in enumerate(parent.states.CASES, 60):
            state = read(state_root/(name+'.json'))
            context = imported.read_parent(D,state,original_policy,canonical,full=True)
            bound = parent.binding(context)
            locked, archive, admitted = parent.admit(D,bound,inputs[200]['corpus'],adapter,None)
            assert locked == context['lock'] and archive == context['archive'] and admitted['actual_cold_import_verified']
            assert admitted['original_complete_test_attested'] is False
            files = bindings.declaration_files([bound],inputs,bindings.ENGINEERING)
            condition = json.loads(files[bindings.OUTPUT+'conditions/'+name+'__batch000.json'])
            capsule = {key:context[key] for key in ('state','original_job','partial','condition','corpus','study','lock','archive','calibration')}
            capsule.update(native_status=context['native']['status'],audit_owner=read(state['audit_reference']['owner']['path']),
                           audit_proof=read(state['audit_reference']['proof']['path']))
            value = dict(binding=bound,condition=condition,plan=inputs[200]['plan'],partition=inputs[200]['partition'],
                         corpus=inputs[200]['corpus'],parent=capsule,cold_owner=read(parent.COLD['owner']['path']),
                         cold_proof=read(parent.COLD['proof']['path']))
            file = capsules/('case'+str(ordinal)+'.json');save(file,value);rows.append(dict(name=file.name,**record(file)))
            assert sum(p.stat().st_size for p in OUT.rglob('*') if p.is_file()) < policy['maximum_output_bytes']
        save(capsules/'index.json',dict(kind='axone_retained_postcal_p7_binding_probe',cases=rows))
        exe,qt,environment = compile_probe()
        with (OUT/'cpp-probe.stdout.log').open('xb') as stdout,(OUT/'cpp-probe.stderr.log').open('xb') as stderr:
            done = subprocess.run([str(exe),str(capsules/'index.json')],stdout=stdout,stderr=stderr,cwd=exe.parent,
                env=environment,timeout=300,creationflags=0x08000000)
        assert done.returncode == 0, 'new_header_metadata_probe_refused'
        cpp = read(OUT/'cpp-probe.stdout.log')
        assert cpp['complete'] and cpp['actual_parents'] == 10 and cpp['refusals'] == 18
        assert not cpp['models_executed'] and not cpp['full_P7_accepted'] and not cpp['production_Native_executed']
        assert Path(cpp['loaded_qt_core']) == qt/'bin/Qt5Core.dll'
        from owned_compiler_auxiliaries import wait_nonconsole_auxiliaries
        result['auxiliary'] = wait_nonconsole_auxiliaries(timeout_seconds=30)
        assert source_closure(SDK) == before
        result.update(complete=True,producer_root=own['root_commit'],actual_python_parents=10,cpp_probe=cpp,
                      base_sdk_unchanged=True,environment_bootstrap_executed=False,
                      full_production_TU_and_accounted_catalog_still_required=True)
    except Exception:
        result['error'] = traceback.format_exc()
    result['finished'] = True;save(OUT/'verification.json',result)
    return 0 if result['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:];own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    OWNER.mkdir(exist_ok=False);state=dict(kind='axone_retained_postcal_p7_binding_source_owner',complete=False,models_executed=False)
    try:
        with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=D/'Reviews/postcal-binding367-source-job-01',
                         memory_bytes=3*1024**3,maximum_processes=16,maximum_wall_seconds=1800) as owned:
            job=owned.wait()
        state['owned_job']=job
        state['verification']=dict(path=str(OUT/'verification.json'),**record(OUT/'verification.json'))
        state['complete']=natural(job) and read(OUT/'verification.json')['complete']
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OWNER/'result.json',state)
    return 0 if state['complete'] else 1


if __name__ == '__main__':raise SystemExit(main())
