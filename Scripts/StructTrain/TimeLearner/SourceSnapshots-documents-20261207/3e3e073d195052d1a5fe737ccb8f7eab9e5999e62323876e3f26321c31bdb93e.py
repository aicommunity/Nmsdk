"""Metadata/failure tests only; these fixtures are not native physics proof.

No trace, simulator, model or production training audit is faked here. The real
fr1648 restoration and audit remain a separate server acceptance operation.
"""
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from .. import linux_closed_cold_train_reader as subject


def record(path):
    p = Path(path).resolve(strict=True); raw = p.read_bytes()
    return dict(path=str(p),size=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def request():
    return dict(kind='timelearner_linux_closed_cold_train_reader',schema_version=1,
        job_id='Classic20k-fr1648-independent-reader',worker_root=subject.BASE,
        actor=subject.BASE+'/operators/native-runtime-reuse-fr1415',actor_commit='cbbde8a18cf60104e0b16f8605db1025dc946f71',
        worker_sha256='a'*64,output=subject.BASE+'/readbacks/Classic20k-fr1648-independent-reader',
        source_catalog=dict(path=subject.ARCHIVE+'/experiments/2026-11-29/Classic20k-invalid-window-native-primary-fr1648.json',
            sha256='22f5b6f86c75ddc8486e06426096b53522b715128b81602251394eed3943270d',size=3268),
        expected=dict(case_files=105,case_bytes=452083703,controls_commit='4491c195241f1579e5252d417abc540c64c3cc72',
            job_sha256='e6bdd23d477e0677b6d0788862bdc299799484500af6668f434883e877295be3',
            execution_file_sha256='fc3cddb422866c3411fd482e44fe5212fd6fb790a0f2b6752498d3eef02b2cf7',
            execution_semantic_sha256='a950af21822042c1bf2f89b573966de02125154d5404e4905d863c43c7a25480',
            package_file_sha256='2f5ebbfbbdc62367a407d9f39bf67066703cf00a01856b02028842411fcc65eb',
            loaded_runtime_files=26,native_trials=24,logical_groups=4,frequency_hz=20000,branch=False,
            outcome='invalid_model',window_rejection='candidate_window_outside_declared_envelope'),
        memory_bytes=6*1024**3,minimum_available_memory_bytes=4*1024**3,minimum_free_bytes=16*1024**3,
        maximum_output_bytes=2*1024**3,maximum_expanded_bytes=1024**3,maximum_wall_seconds=7200)


def catalog():
    q = request()
    return dict(kind='timelearner_closed_negative_cold_Train_primary',schema_version=1,
        original_outcome='invalid_model',completed_boundary=False,raw_native_trials=24,source_case_files=105,
        original_controls_commit=q['expected']['controls_commit'],source_case='/mnt/disk2tb/cold/candidate-Classic-Rs-20000Hz',
        source_runtime_fingerprint='b'*64,all_native_processes_closed=True,
        all_original_case_names_and_bytes_retained=True,actual_loaded_runtime_files_retained=True,
        independent_restore_and_audit_complete=False,new_Train=False,new_Test=False,scientific_verdict=None,
        objects={'bundle.json':{},'primary.tar.xz':{}},members=154,expanded_bytes=534823009,archive_bytes=28907224)


class ColdReaderDeclaration(unittest.TestCase):
    def test_exact_negative_case_declaration_is_unchanged(self):
        q = request(); before = deepcopy(q)
        self.assertEqual(subject.validate_request(q),before)
        self.assertEqual(q,before)
        self.assertEqual(subject.validate_catalog(catalog(),q['expected'])['original_outcome'],'invalid_model')

    def test_physics_overrides_or_fake_run_manifests_are_not_request_fields(self):
        for name in ('threshold','replacement_package','run_manifest','template','retrain'):
            with self.subTest(name=name),self.assertRaisesRegex(ValueError,'request_schema'):
                subject.validate_request(dict(request(),**{name:1}))

    def test_all_source_target_overlap_directions_fail(self):
        for source,target in [('/archive','/archive'),('/archive','/archive/restored'),('/archive/object','/archive')]:
            with self.subTest(source=source,target=target),self.assertRaisesRegex(ValueError,'source_target_overlap'):
                subject.reject_overlap(source,target)
        subject.reject_overlap('/archive','/readbacks/restored')

    def test_foreign_paths_booleans_and_incomplete_budgets_fail(self):
        edits = [lambda q:q.update(memory_bytes=True),lambda q:q.update(maximum_expanded_bytes=1),
                 lambda q:q['source_catalog'].update(path=subject.BASE+'/readbacks/input.json'),
                 lambda q:q.update(actor=subject.BASE+'/../tools'),
                 lambda q:q['expected'].update(native_trials=True),lambda q:q['expected'].update(outcome='exact')]
        for index,edit in enumerate(edits):
            q=request();edit(q)
            with self.subTest(edit=index),self.assertRaises(ValueError):subject.validate_request(q)

    def test_catalog_cannot_turn_collection_into_scientific_completion(self):
        edits = [lambda q:q.update(completed_boundary=True),lambda q:q.update(original_outcome='exact'),
                 lambda q:q.update(raw_native_trials=23),lambda q:q.update(source_case_files=104),
                 lambda q:q.update(new_Test=True),lambda q:q.update(all_native_processes_closed=False),
                 lambda q:q.update(original_controls_commit='0'*40)]
        for index,edit in enumerate(edits):
            q=catalog();edit(q)
            with self.subTest(edit=index),self.assertRaises(ValueError):subject.validate_catalog(q,request()['expected'])


class RestoredMetadataClosure(unittest.TestCase):
    def test_missing_extra_and_changed_case_bytes_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);case=root/'case';case.mkdir();(case/'one').write_bytes(b'one');(case/'empty').write_bytes(b'')
            inventory={p.name:dict(bytes=p.stat().st_size,sha256=record(p)['sha256']) for p in case.iterdir()}
            expected=dict(case_files=2,case_bytes=3)
            self.assertEqual(subject.verify_case_inventory(root,inventory,expected,file_record=record),dict(files=2,bytes=3))
            (case/'extra').write_bytes(b'x')
            with self.assertRaisesRegex(ValueError,'file_closure'):subject.verify_case_inventory(root,inventory,expected,file_record=record)
            (case/'extra').unlink();(case/'one').write_bytes(b'two')
            with self.assertRaisesRegex(ValueError,'bytes_changed'):subject.verify_case_inventory(root,inventory,expected,file_record=record)
            (case/'one').unlink()
            with self.assertRaisesRegex(ValueError,'file_closure'):subject.verify_case_inventory(root,inventory,expected,file_record=record)

    def runtime_fixture(self,root):
        # Plain bytes test path/hash joins only; none is a binary/runtime proof.
        rows=[];retained={}
        for index,raw in enumerate([b'library-a',b'library-b']):
            original=dict(path='/original/lib'+str(index),size=len(raw),sha256=hashlib.sha256(raw).hexdigest())
            rows.append(original);name='runtime/actual-loaded/'+str(index).zfill(3)+'-lib'+str(index)
            p=root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw);retained[name]=deepcopy(original)
        others={}
        for role in ('app-ini','compiler'):
            raw=role.encode();r=dict(path='/original/'+role,size=len(raw),sha256=hashlib.sha256(raw).hexdigest())
            name='runtime/'+role+'/000-'+role;p=root/name;p.parent.mkdir(parents=True);p.write_bytes(raw)
            retained[name]=deepcopy(r);others[role]=r
        return dict(executable=rows[0],resolved_libraries=[rows[1]],app_ini=others['app-ini'],compiler=others['compiler']),rows,retained

    def test_original_absolute_paths_are_labels_not_host_runtime_reads(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);runtime,loaded,retained=self.runtime_fixture(root)
            result=subject.verify_runtime_mapping(root,runtime,loaded,retained,dict(loaded_runtime_files=2),file_record=record)
            self.assertEqual(result['actual_loaded_files'],2)
            self.assertFalse(result['runtime_executed'])
            self.assertFalse(result['original_loader_capture_reattested'])

    def test_duplicate_loaded_paths_or_hidden_unretained_references_fail(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);runtime,loaded,retained=self.runtime_fixture(root)
            duplicate=[loaded[0],loaded[0]]
            with self.assertRaisesRegex(ValueError,'duplicates'):
                subject.verify_runtime_mapping(root,runtime,duplicate,retained,dict(loaded_runtime_files=2),file_record=record)
            runtime['resolved_libraries'][0]=dict(path='/unretained/library',size=3,sha256='f'*64)
            with self.assertRaisesRegex(ValueError,'reference_not_retained'):
                subject.verify_runtime_mapping(root,runtime,loaded,retained,dict(loaded_runtime_files=2),file_record=record)

    def test_relabelled_mapping_and_mutated_retained_bytes_fail(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);runtime,loaded,retained=self.runtime_fixture(root)
            changed=deepcopy(retained);changed['runtime/actual-loaded/000-lib0']['path']='/different/original'
            with self.assertRaisesRegex(ValueError,'mapping_changed'):
                subject.verify_runtime_mapping(root,runtime,loaded,changed,dict(loaded_runtime_files=2),file_record=record)
            (root/'runtime/actual-loaded/000-lib0').write_bytes(b'wrong')
            with self.assertRaisesRegex(ValueError,'runtime_bytes_changed'):
                subject.verify_runtime_mapping(root,runtime,loaded,retained,dict(loaded_runtime_files=2),file_record=record)


class NegativeOutcomeMetadata(unittest.TestCase):
    def metadata(self):
        e=request()['expected'];groups=[dict(purpose='reference',raw_trials=[{} for _ in range(6)]) for _ in range(4)]
        package=dict(kind='timelearner_stopped_state',state_kind='diagnostic',certificate=None,training_outcome='invalid_model',
            reason='retained original reason',model_revision='c'*64,historical_state=dict(measurement_archive=dict(records=groups)))
        execution=dict(kind='timelearner_native_training_execution',schema_version=6,execution='completed',completed_boundary=False,
            training_outcome='invalid_model',native_execution_counts=dict(native_trials=24),model_revision='c'*64)
        # These dictionaries exercise the post-audit metadata join only. They
        # are never supplied to audit_execution or accepted as a Train corpus.
        audit=dict(training_outcome='invalid_model',completed_boundary=False,training_audit=dict(model_revision='c'*64,
            source_audit=dict(logical_groups=4,native_probes=24)))
        return e,execution,package,audit

    def test_valid_negative_result_keeps_reason_and_has_no_scientific_authority(self):
        args=self.metadata();before=deepcopy(args);outcome=subject.verify_negative_boundary(*args)
        self.assertEqual(outcome['outcome'],'invalid_model')
        self.assertEqual(outcome['reason'],'retained original reason')
        self.assertFalse(outcome['completed_boundary']);self.assertFalse(outcome['scientific_authority'])
        self.assertFalse(outcome['training_certificate_verified']);self.assertEqual(args,before)

    def test_completed_exact_certificate_or_partial_groups_cannot_pass_negative_join(self):
        edits=[lambda a:a[1].update(completed_boundary=True),lambda a:a[2].update(training_outcome='exact'),
               lambda a:a[2].update(certificate={}),lambda a:a[2]['historical_state']['measurement_archive']['records'].pop(),
               lambda a:a[3]['training_audit']['source_audit'].update(native_probes=23)]
        for index,edit in enumerate(edits):
            args=self.metadata();edit(args)
            with self.subTest(edit=index),self.assertRaises(ValueError):subject.verify_negative_boundary(*args)


if __name__=='__main__':unittest.main()
