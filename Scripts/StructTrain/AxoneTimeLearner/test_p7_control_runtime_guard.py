"""New operational binding counterexamples; fixtures are not model observations."""
import copy
import hashlib
from pathlib import Path, PureWindowsPath
import tempfile
import unittest

from Scripts.StructTrain.AxoneTimeLearner.test_full_bound_p7_artifacts import fixture as old_documents
from Scripts.StructTrain.AxoneTimeLearner.test_p7_control_runtime_bridge import fixture as old_runtime, captures
import p7_control_runtime_bridge as bridge
import p7_control_runtime_guard as guard


def ref(path,bytes=1,sha='a'*64):return dict(path=str(path),bytes=bytes,sha256=sha)
def key(path):return str(PureWindowsPath(path))


class MemoryEvidence:
    def __init__(self):self.docs={};self.bad=set();self.hashes=[];self.inventories={};self.source_calls=0;self.runtime_calls=[]
    def hash_bound(self,row):
        self.hashes.append(copy.deepcopy(row))
        if key(row['path']) in self.bad:raise ValueError('fixture_physical_hash_mismatch')
    def bound(self,row,maximum=1024**2):
        self.hash_bound(row);return copy.deepcopy(self.docs[key(row['path'])])
    def json(self,path):return copy.deepcopy(self.docs[key(path)])
    def runtime(self,path):
        self.runtime_calls.append(key(path))
        return copy.deepcopy(self.inventories.get(key(path),self.inventory))
    def flags(self,path):return copy.deepcopy(self.base_flags)
    def compiler(self,cache,supervisor):return copy.deepcopy((self.manifest['compiler'],self.compiler_info))
    def source(self,path):
        self.source_calls+=1
        return copy.deepcopy(self.closure)
    def corpus(self,location,root,bin):return copy.deepcopy(self.corpus_inventory)


def fixture():
    m,a,b,args=old_runtime();docs,unused,unused2=old_documents();io=MemoryEvidence()
    for path,value in docs.items():io.docs[key(path)]=value
    b['common_corpus']=dict(kind='fixture_only',source_files=1,source_bytes=1)
    io.docs[key(guard.artifacts.PROOF)]=b
    build_owner=io.docs[key(guard.artifacts.OWNER)]
    build_owner['owned_job']['process_times']['exit_filetime']='124'
    artifact_owner=copy.deepcopy(build_owner);artifact_owner['verification']=ref(guard.ARTIFACT_PROOF)
    artifact_owner['owned_job']['job_name']='fixture-artifact-job'
    artifact_owner['owned_job']['process_times']=dict(creation_filetime='456',exit_filetime='457')
    io.docs[key(guard.ARTIFACT_OWNER)]=artifact_owner
    io.docs[key(guard.ARTIFACT_IDENTITY)]=dict(pid=2,creation_filetime='456',job_name='fixture-artifact-job')
    a.update(finished=True,producer_root='9'*40,build_owner=ref(guard.artifacts.OWNER),
        build_proof=ref(guard.artifacts.PROOF),build_worker_identity=ref(guard.artifacts.JOB_IDENTITY),
        runtime_manifest=ref(guard.ARTIFACT_MANIFEST),
        closed_build_records={name:ref(guard.artifacts.BUILD/name,0 if name.endswith('stderr.log') else 1)
                              for name in guard.BUILD_RECORDS})
    m['build_flags'].update(closed_build_owner_sha256='a'*64,closed_build_proof_sha256='a'*64,
        source_corpus_inventory_sha256='a'*64,linked_inventory_sha256='a'*64)
    m['runtime_identity']=bridge.runtime_content_identity(m);m['runtime_fingerprint']=bridge.digest_json(m['runtime_identity'])
    a['runtime_fingerprint']=m['runtime_fingerprint']
    io.docs[key(guard.ARTIFACT_PROOF)]=a;io.docs[key(guard.ARTIFACT_MANIFEST)]=m
    io.docs[key(guard.C/'full-p7-artifacts412-source-01/source.json')]=dict(root_commit='9'*40,entry_record=dict(bytes=1,sha256='8'*64))
    io.docs[key(guard.RESOLVED)]=dict(build=r'C:\Build',common_corpus=dict(directory=b['materialized_source_directory']))
    plan_path=guard.artifacts.full.CONTROL.removeprefix('Bin/')
    io.docs[key(guard.artifacts.BUILD/'extension-source-files.json')]=dict(root={},Bin={plan_path:dict(bytes=1,sha256='a'*64)})
    io.docs[key(PureWindowsPath(b['materialized_source_directory'])/'Bin'/plan_path)]=dict(
        source_model_count=310,source_task_count=16740,case_ids=list(bridge.CASES),parallel_workers=10,
        controlled_condition_id='fixture_model__batch_000')
    io.manifest=m;io.inventory=a['runtime_inventory'];io.base_flags=args['base_flags']
    io.compiler_info=args['compiler_info'];io.closure=m['source_closure'];io.corpus_inventory=b['common_corpus']
    spec=dict(kind='axone_P7_control_runtime_guard_request',schema_version=1,
        artifact_owner=ref(guard.ARTIFACT_OWNER),artifact_worker_identity=ref(guard.ARTIFACT_IDENTITY),
        build_owner=ref(guard.artifacts.OWNER),build_worker_identity=ref(guard.artifacts.JOB_IDENTITY),
        artifact_source=ref(guard.C/'full-p7-artifacts412-source-01/source.json'),
        resolved_build_policy=ref(guard.RESOLVED),cache=ref(r'C:\Build\CMakeCache.txt'),
        compiler_info=ref(args['compiler_info']['path'],args['compiler_info']['size'],args['compiler_info']['sha256']),
        supervisor=ref(args['supervisor']['path'],args['supervisor']['size'],args['supervisor']['sha256']))
    return spec,io


def closed_controls():
    spec,io=fixture();before=guard.preflight(spec,io);family=before['control_family'];ctx=before['context']
    execution_ref=ref(guard.D/'Seals'/(family+'-execution-01')/'pointer.archive.json')
    execution=guard.D/'Experiments'/(family+'-execution-01')
    io.docs[key(execution_ref['path'])]=dict(attempt_relative='Experiments/'+family+'-execution-01')
    report=dict(cases={})
    for case in bridge.CASES:
        suffix='s0' if case=='serial_0' else 'p'+case.split('_')[1];attempt=family+'-'+suffix+'-01'
        native_ref=ref(guard.D/'Seals'/attempt/'pointer.archive.json');report['cases'][case]=dict(native_pointer=native_ref)
        io.docs[key(native_ref['path'])]=dict(attempt_relative='NativeChecks/'+attempt)
        gate=guard.D/'NativeChecks'/attempt
        rt=bridge.prospective_gate(ctx,str(guard.D/'Runtime'/attempt),loader_environment=ctx['artifact_loader_environment'])
        boundary,loaded=captures(rt)
        for path,value in ((gate/'runtime.json',rt),(gate/'native-gate/process/boundary-loaded-files.json',boundary),
                           (gate/'native-gate/process/loaded-files.json',loaded)):
            io.docs[key(path)]=value
    io.docs[key(execution/'result.json')]=report
    aggregate=dict(kind='axone_robustness_window_control_analysis',analysis_complete=True,
        group_execution_accepted_for_P7_control=True,independent_group_audit_complete=True,
        independent_raw_artifact_readback=True,live_quantity_registry_rechecked=True,
        actual_native_cases=11,maximum_verified_workers=10,source_model_count=310,source_task_count=16740,
        source_commit=ctx['execution_root'],source_closure=ctx['source_closure'],controlled_condition_id=before['controlled_condition_id'],
        runtime_inventory=ctx['runtime_inventory'],prospective_runtime_sha256=before['prospective_control_fingerprint'],
        models_executed=False,training_performed=False,calibration_performed=False,
        scientific_group_execution_accepted=False,runtime_execution_authorized=False)
    return spec,io,before,execution_ref,aggregate


class P7ControlRuntimeGuardTests(unittest.TestCase):
    def test_preflight_binds_closed_owners_files_and_full_plan_without_authorizing_native(self):
        spec,io=fixture();before=copy.deepcopy((spec,io.docs))
        result=guard.preflight(spec,io)
        self.assertTrue(result['physical_inputs_rehashed']);self.assertTrue(result['closed_411_and_412_bound'])
        self.assertFalse(result['native_execution_authorized']);self.assertFalse(result['scientific_P7_admitted'])
        self.assertEqual((spec,io.docs),before)
        self.assertIn(key(bridge.ARTIFACT_RUNTIME),io.runtime_calls)

    def test_empty_successful_stderr_is_retained_and_hashed(self):
        spec,io=fixture();guard.preflight(spec,io)
        self.assertTrue(any(r['bytes']==0 and r['path'].endswith('stderr.log') for r in io.hashes))

    def test_live_failed_forced_or_zero_lifetime_owner_refused(self):
        for field,value in (('execution','running'),('returncode',1),('descendants_terminated',True),('all_processes_closed',False)):
            spec,io=fixture();io.docs[key(guard.ARTIFACT_OWNER)]['owned_job'][field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):guard.preflight(spec,io)
        spec,io=fixture();io.docs[key(guard.ARTIFACT_OWNER)]['owned_job']['process_times']['exit_filetime']='456'
        with self.assertRaises(ValueError):guard.preflight(spec,io)

    def test_original_worker_identity_is_required_for_both_closed_jobs(self):
        for path in (guard.ARTIFACT_IDENTITY,guard.artifacts.JOB_IDENTITY):
            spec,io=fixture();io.docs[key(path)]['creation_filetime']='999'
            with self.subTest(path=path),self.assertRaises(ValueError):guard.preflight(spec,io)

    def test_artifact_cannot_refer_to_another_build(self):
        spec,io=fixture();io.docs[key(guard.ARTIFACT_PROOF)]['build_owner']['sha256']='f'*64
        with self.assertRaisesRegex(ValueError,'same_closed_build'):guard.preflight(spec,io)

    def test_closed_proof_hashes_must_be_the_ones_in_artifact_flags(self):
        spec,io=fixture();spec['build_owner']['sha256']='f'*64
        io.docs[key(guard.ARTIFACT_PROOF)]['build_owner']['sha256']='f'*64
        with self.assertRaisesRegex(ValueError,'closed_build_digests'):guard.preflight(spec,io)

    def test_physical_artifact_controller_and_its_producer_are_bound(self):
        spec,io=fixture();io.docs[key(spec['artifact_source']['path'])]['root_commit']='e'*40
        with self.assertRaisesRegex(ValueError,'physical_producer'):guard.preflight(spec,io)
        spec,io=fixture();io.bad.add(key(guard.C/'admit-full-p7-runtime412.py'))
        with self.assertRaisesRegex(ValueError,'physical_hash'):guard.preflight(spec,io)

    def test_all_build_records_required_and_physical_bytes_rechecked(self):
        spec,io=fixture();io.docs[key(guard.ARTIFACT_PROOF)]['closed_build_records'].pop('compile.rsp')
        with self.assertRaisesRegex(ValueError,'complete_build_records'):guard.preflight(spec,io)
        spec,io=fixture();io.bad.add(key(guard.artifacts.BUILD/'canonical-extension.obj'))
        with self.assertRaisesRegex(ValueError,'physical_hash'):guard.preflight(spec,io)

    def test_cache_path_and_resolved_compiler_info_cannot_be_substituted(self):
        spec,io=fixture();spec['cache']['path']=r'C:\Other\CMakeCache.txt'
        with self.assertRaises(ValueError):guard.preflight(spec,io)
        spec,io=fixture();io.compiler_info['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'physical_resolved_compiler'):guard.preflight(spec,io)

    def test_actual_compiler_backend_and_supervisor_files_are_hashed(self):
        for field in ('compiler','windows_backend'):
            spec,io=fixture();io.bad.add(key(io.manifest[field]['path']))
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,'physical_hash'):guard.preflight(spec,io)
        spec,io=fixture();io.bad.add(key(spec['supervisor']['path']))
        with self.assertRaisesRegex(ValueError,'physical_hash'):guard.preflight(spec,io)

    def test_qt_conf_or_private_source_closure_change_refused(self):
        spec,io=fixture();io.inventory=copy.deepcopy(io.inventory);io.inventory['qt.conf']['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'physical_artifact_inventory'):guard.preflight(spec,io)
        spec,io=fixture();io.closure=copy.deepcopy(io.closure);io.closure['root']['status']=' M file'
        with self.assertRaisesRegex(ValueError,'physical_execution_source'):guard.preflight(spec,io)

    def test_common_corpus_bytes_and_exact_full_control_plan_required(self):
        spec,io=fixture();io.corpus_inventory=dict(io.corpus_inventory,source_bytes=2)
        with self.assertRaisesRegex(ValueError,'physical_common_corpus'):guard.preflight(spec,io)
        spec,io=fixture();path=next(p for p in io.docs if p.endswith('window-control-v1\\plan.json'))
        io.docs[path]['source_task_count']=54
        with self.assertRaisesRegex(ValueError,'full_control_plan'):guard.preflight(spec,io)

    def test_preflight_detects_source_change_during_reading(self):
        spec,io=fixture();original=io.source
        def changed(path):
            value=original(path)
            if io.source_calls>1:value['root']['status']=' M late'
            return value
        io.source=changed
        with self.assertRaisesRegex(ValueError,'changed_during_preflight'):guard.preflight(spec,io)

    def test_postflight_requires_real_full_aggregate_and_all_eleven_copies(self):
        spec,io,before,ref,aggregate=closed_controls();calls=[]
        def reader(data,path):calls.append((str(data),str(path)));return copy.deepcopy(aggregate)
        result=guard.postflight(spec,before,ref,io,aggregate_readback=reader)
        self.assertEqual(len(calls),1);self.assertEqual(result['runtime_bridge']['actual_control_manifests_read'],11)
        self.assertTrue(result['artifact_bound_control_accepted']);self.assertFalse(result['scientific_P7_admitted'])

    def test_archive_only_or_summary_only_aggregate_is_insufficient(self):
        for field,value in (('live_quantity_registry_rechecked',False),('independent_raw_artifact_readback',False),
                            ('actual_native_cases',10),('source_task_count',54),('prospective_runtime_sha256','0'*64)):
            spec,io,before,ref,aggregate=closed_controls();aggregate[field]=value
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,'complete_independent_aggregate'):
                guard.postflight(spec,before,ref,io,aggregate_readback=lambda *_:aggregate)

    def test_postflight_requires_exact_original_execution_pointer_and_native_members(self):
        spec,io,before,ref,aggregate=closed_controls();ref['path']=r'E:\Other\pointer.archive.json'
        with self.assertRaises(ValueError):guard.postflight(spec,before,ref,io,aggregate_readback=lambda *_:aggregate)
        spec,io,before,ref,aggregate=closed_controls();path=next(p for p in io.docs if p.endswith('-p9-01\\pointer.archive.json'))
        io.docs[path]['attempt_relative']='NativeChecks/foreign'
        with self.assertRaisesRegex(ValueError,'native_pointer_scope'):
            guard.postflight(spec,before,ref,io,aggregate_readback=lambda *_:aggregate)

    def test_capture_physical_files_and_each_private_qt_conf_are_rechecked(self):
        spec,io,before,ref,aggregate=closed_controls();io.bad.add(key(r'C:\Windows\System32\kernel32.dll'))
        with self.assertRaisesRegex(ValueError,'physical_hash'):guard.postflight(spec,before,ref,io,aggregate_readback=lambda *_:aggregate)
        spec,io,before,ref,aggregate=closed_controls();changed=copy.deepcopy(io.inventory);changed['qt.conf']['sha256']='0'*64
        io.inventories[key(guard.D/'Runtime'/(before['control_family']+'-p9-01'))]=changed
        with self.assertRaisesRegex(ValueError,'private_inventory_changed'):
            guard.postflight(spec,before,ref,io,aggregate_readback=lambda *_:aggregate)

    def test_changed_preflight_or_corpus_during_aggregate_reading_refused(self):
        spec,io,before,ref,aggregate=closed_controls();before['control_family']='foreign'
        with self.assertRaisesRegex(ValueError,'preflight_changed'):guard.postflight(spec,before,ref,io,aggregate_readback=lambda *_:aggregate)
        spec,io,before,ref,aggregate=closed_controls()
        def changed(*unused):io.corpus_inventory=dict(io.corpus_inventory,source_bytes=999);return aggregate
        with self.assertRaises(ValueError):guard.postflight(spec,before,ref,io,aggregate_readback=changed)

    def test_control_capture_cannot_change_while_independent_aggregate_runs(self):
        spec,io,before,ref,aggregate=closed_controls()
        def changed(*unused):
            path=next(p for p in io.docs if p.endswith('-p9-01\\native-gate\\process\\loaded-files.json'))
            io.docs[path][-1]['sha256']='0'*64
            return aggregate
        with self.assertRaisesRegex(ValueError,'metadata_changed_during_aggregate'):
            guard.postflight(spec,before,ref,io,aggregate_readback=changed)

    def test_physical_adapter_hashes_real_file_and_rejects_changed_bytes(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'input.json';raw=b'{"value":1}';path.write_bytes(raw)
            row=dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest());io=guard.PhysicalEvidence()
            self.assertEqual(io.bound(row),dict(value=1));path.write_bytes(b'{"value":2}')
            with self.assertRaisesRegex(ValueError,'physical_hash'):io.bound(row)

    def test_physical_adapter_rejects_oversize_duplicates_and_nonfinite_json(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'input.json';io=guard.PhysicalEvidence()
            for raw in (b'{"v":1,"v":2}',b'{"v":NaN}'):
                path.write_bytes(raw);row=dict(path=str(path),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
                with self.assertRaises(ValueError):io.bound(row)
            with self.assertRaisesRegex(ValueError,'bounded_json'):io.bound(row,maximum=1)

    def test_physical_runtime_inventory_keeps_relative_files_and_rejects_extra_asset(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);io=guard.PhysicalEvidence()
            names=(bridge.EXE,'NeuroModelerConsole.ini','qt.conf','Qt5Core.dll','platforms/qoffscreen.dll')
            for name in names:
                path=root/name;path.parent.mkdir(exist_ok=True);path.write_bytes(name.encode())
            result=io.runtime(root)
            self.assertEqual(set(result),set(names))
            self.assertEqual(result['platforms/qoffscreen.dll']['sha256'],hashlib.sha256(b'platforms/qoffscreen.dll').hexdigest())
            (root/'foreign.tmp').write_bytes(b'extra')
            with self.assertRaisesRegex(ValueError,'unexpected_runtime_asset'):io.runtime(root)


if __name__=='__main__':unittest.main()
