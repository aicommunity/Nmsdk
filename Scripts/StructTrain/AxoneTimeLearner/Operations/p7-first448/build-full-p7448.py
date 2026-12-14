"""First canonical closed436 P7 compile/listing after actual execution SDK.

Not registered by source qualification. Actual policy/SDK require genuine
closed436/434/432 and published Bin; no model test bodies are authorized here.
"""
import ast
import hashlib
import importlib.util
import json
import os
from pathlib import Path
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
OWN = C/'full-bound-p7411-source-04'
OWNER = C/'full-bound-p7411-owner-02'
OUT = D/'Reviews/full-bound-p7411-build-02'
ADMISSION = D/'Reviews/full-bound-p7411-admission-02'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
sys.path[:0] = [str(OWN), str(SDK)]
from native_test_extension import build, files, git, read, record, save
from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
from Scripts.StructTrain.TimeLearner.runtime import source_closure


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec); sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and job['returncode'] == 0 and
            job['all_processes_closed'] and not job['descendants_terminated'])


def bound(ref, maximum=1024**2):
    assert record(ref['path']) == {key: ref[key] for key in ('bytes', 'sha256')}
    return read(ref['path'], maximum)


MIB,GIB=1024**2,1024**3
PREFIX='Scripts/StructTrain/AxoneTimeLearner/'
SCRIPTS=PREFIX


def selected_functions(path,names):
    tree=ast.parse(path.read_bytes(),filename=str(path));nodes=[]
    for name in names:
        found=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name==name]
        assert len(found)==1;nodes.append(found[0])
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(path),'exec'),globals())


def declaration():
    own=read(OWN/'source.json');assert record(__file__)==own['entry_record']
    packet=own['packet_verification'];assert record(OWN/packet['name'])=={k:packet[k] for k in ('bytes','sha256')}
    checked=read(OWN/packet['name'])
    assert checked['complete'] and not checked['project_code_or_tests_executed'] and not checked['builds_or_models_executed']
    assert all(r['all_selected_objects_present'] and not r['alternates_or_remotes_used'] for r in checked['checks'])
    for package in own['packs']:
        path=OWN/package['name'];assert record(path)=={k:package[k] for k in ('bytes','sha256')}
        with path.open('rb') as stream:
            done=subprocess.run([str(GIT),'-C',str(CACHE/package['repository_path']),'index-pack','--stdin'],
                                stdin=stream,capture_output=True,creationflags=0x08000000)
        assert done.returncode==0,done.stderr.decode(errors='replace')
    for row in own['files']:
        path=OWN/row['name'];assert record(path)=={k:row[k] for k in ('bytes','sha256')}
        assert path.read_bytes()==git(GIT,CACHE,'show',row.get('source_commit',own['root_commit'])+':'+row['workspace_path'])
        if path.suffix=='.py':ast.parse(path.read_bytes(),filename=str(path))
    assert git(GIT,CACHE,'rev-parse',own['root_commit']+':Bin').decode().strip()==own['bin_commit']
    assert record(OWN/'protocol.json')==own['policy_record']
    assert (OWN/'protocol.json').read_bytes()==git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+own['policy_workspace_path'])
    p=read(OWN/'protocol.json')
    assert p['kind']=='axone_actual_full_bound_P7_build_controller' and p['schema_version']==2
    assert p['source_epoch']==4
    assert p['execution_source']==dict(root_commit='4683d09e347a2fcbfe3e8cdf60458204e24365ba',
                                      bin_commit='fade7f5a20c4a4639faeb7018530a42a3926343a')
    assert p['actual_build_allowed'] is p['compiler_allowed'] is True
    assert p['models_allowed'] is p['scientific_P7_admitted'] is False
    assert p['limits']==dict(memory_bytes=6*1024**3,maximum_processes=16,maximum_wall_seconds=7200)
    accepted=p['inputs446'];owner=bound(accepted['owner']);proof=bound(accepted['proof'])
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job']) and proof['complete']
    assert owner['verification']==accepted['proof'] and proof['qualified_dependency_records']==79
    selected_functions(OWN/'qualified_inputs446.py',('source_record','qualified_source'))
    source_policy=read(OWN/'inputs-protocol.json')
    assert (OWN/'inputs-protocol.json').read_bytes()==git(GIT,CACHE/'Bin','show',own['bin_commit']+':'+p['inputs_policy_workspace_path'])
    delta=qualified_source(own,source_policy)
    assert len(delta['qualified_dependency_records'])==79
    assert proof['actual_source_qualification_complete'] and proof['compiled_sdk_unchanged']
    accepted=p['materializer447'];owner=bound(accepted['owner']);materializer=bound(accepted['proof'])
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job']) and materializer['complete']
    assert owner['verification']==accepted['proof']
    assert materializer['source_tests']==dict(tests_run=2,failures=0,errors=0,skipped=0)
    assert materializer['retained_passing_tests']==7 and materializer['composite_accepted_test_cases']==9
    assert materializer['materializer_module_bytes_unchanged'] and materializer['passing_cases_and_shared_setup_AST_unchanged']
    assert record(OWN/'p7_bounded_materialization.py')==p['bounded_materializer_record']
    lifecycle=p['compiler_lifecycle_qualification'];owner=bound(lifecycle['owner']);proof=bound(lifecycle['proof'])
    assert owner['finished'] and owner['complete'] and natural(owner['owned_job']) and proof['complete']
    assert owner['verification']==lifecycle['proof'] and proof['source_tests']==dict(tests_run=11,failures=0,errors=0,skipped=0)
    assert record(OWN/'owned_compiler_auxiliaries.py')==lifecycle['source_records']['owned_compiler_auxiliaries.py']
    old_helper=Path(r'C:\Projects\nmsdk-axone-control\native-extension373-source-01\native_test_extension.py')
    assert record(old_helper)==lifecycle['source_records']['native_test_extension.py']
    import p7_common_corpus
    p7_common_corpus.compiler_core_unchanged((OWN/'native_test_extension.py').read_bytes(),old_helper.read_bytes())
    return own,p


def installed_sdk(execution_own,p,execution):
    owner_path=Path(p['execution_sdk_owner_path']);assert owner_path==C/'p7-sdk448-owner-03/result.json'
    assert p['execution_sdk_closed_owner']['path']==str(owner_path)
    owner=bound(p['execution_sdk_closed_owner']);assert owner['finished'] and owner['complete'] and natural(owner['owned_job'])
    assert owner['verification']==p['execution_sdk_closed_proof']
    proof=bound(owner['verification']);identity=read(C/'p7-sdk448-job-03/owned-process.json')
    assert owner['owned_job']['process_times']['creation_filetime']==identity['creation_filetime']
    assert owner['owned_job']['job_name']==identity['job_name']
    assert proof['finished'] and proof['complete'] and proof['producer_root']==execution_own['root_commit'] and proof['bin_commit']==execution_own['bin_commit']
    assert proof['execution_sdk']==str(execution) and proof['all_eight_repositories_independent'] and proof['source_closure_verified']
    assert not proof['models_executed'] and not proof['compiler_executed'] and not proof['old_SDKs_changed']
    inventory=bound(proof['working_inventory'],32*1024**2)
    selected_functions(OWN/'prepare-execution-sdk448.py',('physical_inventory',))
    assert physical_inventory(execution,2*1024**3)==inventory
    refs=[dict(path=str(owner_path),**record(owner_path)),owner['verification'],proof['working_inventory'],
          dict(path=str(C/'p7-sdk448-job-03/owned-process.json'),**record(C/'p7-sdk448-job-03/owned-process.json'))]
    return refs,inventory


def bind_materializer(own,p,selected):
    import native_test_extension as helper
    import p7_bounded_materialization as bounded
    common=Path(selected['common_corpus']['directory'])
    measured={row['scope']:row for row in p['measured_source_scopes']}
    assert set(measured)=={'Tests/Integration','Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6',
                           'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7'}
    assert sum(row['bytes'] for row in measured.values())==147811791
    def materialize(program,repository,commit,scope,destination):
        assert Path(program)==GIT and scope in measured
        row=measured[scope];is_tests=scope=='Tests/Integration'
        assert Path(repository)==(CACHE if is_tests else CACHE/'Bin')
        assert commit==(p['frozen_test_source']['root_commit'] if is_tests else own['bin_commit'])
        expected=common if is_tests else common/'Bin';assert Path(destination)==expected
        assert not expected.is_symlink() and not expected.is_junction()
        expected.mkdir(exist_ok=True)
        label=hashlib.sha256(scope.encode()).hexdigest()[:16]
        return bounded.materialize(program,repository,commit,scope,destination,
            stderr_path=OUT/('bounded-materialize-'+label+'.stderr.log'),maximum_files=row['files'],
            maximum_source_bytes=max(1,row['bytes']),expected_files=row['files'],expected_bytes=row['bytes'])
    helper.materialize=materialize


def worker():
    state = dict(complete=False, compiler_executed=False, models_executed=False, scientific_P7_admitted=False)
    context = {}
    try:
        own, policy = declaration(); ADMISSION.mkdir(exist_ok=False)
        import full_bound_p7_build as full
        import closed_p7_projection as original
        execution_own=dict(policy['execution_source'])
        execution = C.parent/'nmsdk-axone-sdks'/execution_own['root_commit'][:8]
        assert policy['execution_sdk_rule'] == 'C:/Projects/nmsdk-axone-sdks/<root8>'
        assert policy['build_policy_mode'] == 'qualified_full_bound_P7_from_closed436'
        # All runtime-controller modules come from one published execution SDK.
        sys.path[:0] = [str(execution/'Scripts/StructTrain/AxoneTimeLearner'), str(execution)]
        historical=ast.parse((OWN/'author-bound-p7407.py').read_bytes())
        assignment=next(node for node in historical.body if isinstance(node,ast.Assign) and
                        any(isinstance(target,ast.Name) and target.id=='PINNED' for target in node.targets))
        exec(compile(ast.Module(body=[assignment],type_ignores=[]),'qualified407_PINNED','exec'),globals())
        selected_functions(OWN/'author-bound-p7407.py',('pin_source',))
        pin_source(execution)
        compute = load('accounted_compute_handoff', execution/'Scripts/StructTrain/AxoneTimeLearner/accounted_compute_handoff.py')
        import bound_p7_authoring as authoring
        initial = source_closure(execution); compiled = source_closure(SDK)
        identity = full.execution_identity(execution_own, initial, compiled)
        save(ADMISSION/'execution-source-identity.json', identity)
        sdk_refs,sdk_inventory=installed_sdk(execution_own,policy,execution)
        save(ADMISSION/'execution-sdk-records.json',sdk_refs)
        seal = load('full411_actual_seal', execution/'Scripts/StructTrain/AxoneTimeLearner/Seal-Server15Attempt.py')
        data, marker, unused = seal.root_identity(D, '7d37d9df-beda-4bdd-9cc2-7068e364f154'); assert data == D
        def prepare():
            gate = full.closed_derivative(policy['source_derivative_publication'],
                lambda ref: authoring.read_reference(ref, maximum=32*1024**2),
                lambda ref: original.closed_authoring(ref, lambda row: authoring.read_reference(row, maximum=32*1024**2)))
            inventory = authoring.read_reference(gate['inventory'], maximum=32*1024**2)
            scope = Path(gate['projection_directory'])
            def physical(name):
                original.member(name); path = scope/name
                for part in (path, *path.parents):
                    assert not part.is_symlink() and not part.is_junction()
                    if part == scope: break
                assert path.is_file() and 0 < path.stat().st_size <= 1024**2
                return path.read_bytes()
            entries = files(GIT, CACHE/'Bin', execution_own['bin_commit'], full.P7.removeprefix('Bin/').rstrip('/'))
            admitted = full.admitted_data(gate, inventory, physical,
                lambda name: entries.get(name.removeprefix('Bin/'), {}).get('oid'))
            pred = json.loads(physical(full.PRED))
            handoff = compute.readback(data, pred, seal)
            base_raw = git(GIT, CACHE/'Bin', 'show', execution_own['bin_commit']+':'+policy['base_build_template_workspace_path'])
            assert 0 < len(base_raw) <= 1024**2
            import hashlib
            assert dict(bytes=len(base_raw), sha256=hashlib.sha256(base_raw).hexdigest()) == policy['base_build_template_record']
            selected = full.build_policy(json.loads(base_raw), execution_own, policy['frozen_test_source'], identity, admitted)
            assert selected['limits'] == policy['limits']
            assert selected['compiler_lifecycle_qualification'] == policy['compiler_lifecycle_qualification']
            bind_materializer(execution_own,policy,selected)
            context.update(gate=gate, inventory=inventory, physical=physical, handoff=handoff, build_policy=selected)
            save(ADMISSION/'resolved-build-policy.json', selected)
            save(ADMISSION/'published-data-admission.json', admitted)
            save(ADMISSION/'closed-input-records.json', gate['records'])
            return admitted

        def recheck(unused):
            assert source_closure(execution) == initial and source_closure(SDK) == compiled
            assert physical_inventory(execution,2*1024**3)==sdk_inventory
            for reference in sdk_refs:
                assert record(reference['path'])=={key:reference[key] for key in ('bytes','sha256')}
            assert compute.changed(dict(P4_terminal_readback=context['handoff'])) is None
            for ref in context['gate']['records']:
                assert record(ref['path']) == {key: ref[key] for key in ('bytes', 'sha256')}
            import hashlib
            for name, ref in context['inventory']['files'].items():
                raw = context['physical'](name)
                assert dict(bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest()) == ref

        def compile_once(unused):
            context['build_entered'] = True
            result = build(execution_own, context['build_policy'], OUT, GIT, CACHE, source_closure)
            context['completed_build_result'] = result
            return result

        state = full.execute(prepare=prepare, recheck=recheck, compile_and_list=compile_once)
        gate=context['gate']
        state.update(execution_source_identity=identity,
            derivative_route=gate['derivative_route'],source_authoring_route=gate['source_authoring_route'],
            source_derivative_publication=gate['publication'],source_authoring_publication=gate['source_authoring_publication'],
            catalogue_publication=gate['catalogue_publication'],actual_closed_derivative_source_readback=True,
            actual_closed_catalogue_handoff_readback=True,bounded_materializer_record=policy['bounded_materializer_record'],
            actual_execution_sdk_records=sdk_refs,models_executed=False,compiler_executed=True,
            actual_full_bound_compile_completed=True, scientific_P7_admitted=False,
            wrapper_producer_root=own['root_commit'], wrapper_record=record(__file__),
            wrapper_producer_bin=own['bin_commit'],execution_source=execution_own,
            wrapper_source_descriptor=dict(path=str(OWN/'source.json'),**record(OWN/'source.json')),
            runtime_artifact_and_actual1plus10_still_required=True)
    except Exception:
        state['complete'] = False; state['error'] = traceback.format_exc()
        completed = context.get('completed_build_result')
        state['compiler_executed'] = True if (OUT/'compile-result.json').is_file() else (
            None if context.get('build_entered') else False)
        if completed is not None:
            state['completed_build_result'] = completed
            state['successful_codegen_must_not_be_repeated'] = True
    state['finished'] = True; OUT.mkdir(exist_ok=True); save(OUT/'verification.json', state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']: return worker()
    assert not sys.argv[1:]; own = read(OWN/'source.json'); assert record(__file__) == own['entry_record']
    OWNER.mkdir(exist_ok=False); state = dict(complete=False, models_executed=False, scientific_P7_admitted=False)
    try:
        with OwnedWorker(python=sys.executable, entry=Path(__file__), arguments=['--worker'],
                         output=C/'full-bound-p7411-job-02', memory_bytes=6*1024**3,
                         maximum_processes=16, maximum_wall_seconds=7200) as owned:
            job = owned.wait()
        state['owned_job'] = job
        if (OUT/'verification.json').is_file():
            state['verification'] = dict(path=str(OUT/'verification.json'), **record(OUT/'verification.json'))
            state['complete'] = natural(job) and read(OUT/'verification.json')['complete']
    except Exception: state['error'] = traceback.format_exc()
    state['finished'] = True; save(OWNER/'result.json', state)
    return 0 if state['complete'] else 1


if __name__ == '__main__': raise SystemExit(main())
