"""Request and scheduling contracts only; no native/numerical success fixtures."""
from copy import deepcopy
from pathlib import Path
import json
import os
import tempfile
import threading
import unittest
from unittest.mock import Mock,patch

from .. import stock_gen_psi_coordinator as subject
from ..model_identity import canonical_model_sha256 as digest
from ..native_evidence import EvidenceError

GIB=1024**3
BASE='/media/user/Data/TimeLearnerRefactor'
DATA='/mnt/disk2tb/Nmsdk-StructTrainExpData'


def record(path):
    return dict(path=path,size=123,sha256='a'*64)


def request(operation='cases'):
    gate=BASE+'/readbacks/closed-native-gate'
    archive='/media/user/Data/Nmsdk-StructTrainExpArchive'
    return dict(kind='timelearner_stock_gen_psi_coordinator',schema_version=1,job_id='StockGenPsi-contract',
        matrix_id='StockGenPsi-scientific-matrix',operation=operation,case_subset=None,
        shared_admission=None if operation=='admission' else record(BASE+'/readbacks/admission/shared-admission.json'),
        prior_batches=[] if operation=='admission' else [record(BASE+'/readbacks/admission/terminal.json')],
        actor_commit='b'*40,python_source=BASE+'/actor',execution_root=BASE,sdk_source=BASE+'/sdk',
        runtime_manifest=record(BASE+'/runtime/runtime.json'),runtime_fingerprint='c'*64,
        source_jobs={t:record(BASE+'/requests/source/'+t+'.json') for t in subject.TOPOLOGIES},
        profile_family_intervention=subject.PROFILE_FAMILY_INTERVENTION,patterns=record(BASE+'/inputs/eight-patterns.json'),
        case_order=list(subject.CASE_IDS),resource_registry=BASE+'/resource-reservations.sqlite3',
        resource_policy='existing_pool_v2',volume_registry=BASE+'/disk2tb-volume-reservations.sqlite3',
        root_volume_registry=BASE+'/root-volume-reservations.sqlite3',data_root=DATA,
        archive_root=archive,archive_marker=record(archive+'/archive.root.json'),
        data_marker=record(DATA+'/data.root.json'),controller_directory=BASE+'/owners/coordinator/process/contained',
        gate_directory=gate,gate_inputs={name:record(gate+'/'+name) for name in subject.GATE_FILES},
        limits=dict(preflight_wall_seconds=300,control_wall_seconds=900,train_wall_seconds=39600,
            evaluation_wall_seconds=3600,maximum_whole_seconds=80000,capacity_wait_seconds=3600,
            postprocessing_wall_seconds=7200,archive_wall_seconds=3600,
            native_memory_bytes=8*GIB,native_tasks=128,controller_memory_bytes=16*GIB,controller_tasks=128,
            maximum_stage_bytes=4*GIB,maximum_total_data_bytes=4*GIB,maximum_root_new_bytes=4*GIB,
            maximum_archive_new_bytes=8*GIB,archive_min_free_bytes=16*GIB,
            minimum_root_free_bytes=16*GIB,minimum_data_free_bytes=16*GIB))


def patterns():
    rows=[]
    for i in range(8):
        isi=[.01,.08+i*.001,.16,.24]
        rows.append(dict(sample_id='metadata-pattern-'+str(i),label='target' if i==0 else 'foil',
                         pattern_hash=digest(isi),pattern_isi=isi))
    return rows


def boundary(outcome='budget_exhausted',execution='completed',completed=False):
    """Administrative boundary tokens only; no measurements or certificate."""
    e=dict(execution=execution,training_outcome=outcome,completed_boundary=completed,model_revision='d'*64,
           package_path='train_learned_state.json' if completed else 'train_stopped_state.json')
    a=dict(training_outcome=outcome,completed_boundary=completed,training_audit=dict(model_revision='d'*64))
    return e,a


class TrustedRequest(unittest.TestCase):
    def test_explicit_complete_request_is_preserved_without_execution_claim(self):
        q=request();before=deepcopy(q)
        self.assertEqual(subject.validate_request(q),before);self.assertEqual(q,before)
        self.assertEqual(len(q['case_order']),6)
        self.assertNotIn('native_execution_verified',q)

    def test_unknown_fields_and_schema_cannot_select_an_alternate_framework(self):
        for key in ('code','script','new_Train','override_physics','native_backend','legacy_request'):
            with self.subTest(key=key),self.assertRaises(EvidenceError):
                subject.validate_request(dict(request(),**{key:True}))
        for version in (True,0,2,'1',None):
            with self.subTest(version=version),self.assertRaises(EvidenceError):
                subject.validate_request(dict(request(),schema_version=version))

    def test_six_case_population_and_order_are_exact(self):
        for order in (list(reversed(subject.CASE_IDS)),list(subject.CASE_IDS[:-1]),
                      list(subject.CASE_IDS)+[subject.CASE_IDS[0]]):
            with self.subTest(order=order),self.assertRaises(EvidenceError):
                subject.validate_request(dict(request(),case_order=order))

    def test_paths_aliases_windows_drives_and_foreign_marker_are_rejected(self):
        for path in ('actor','C:/actor','/a/../actor','/a//actor','//server/actor','/'):
            q=request();q['python_source']=path
            with self.subTest(path=path),self.assertRaises(EvidenceError):subject.validate_request(q)
        q=request();q['data_marker']['path']=DATA+'/other.json'
        with self.assertRaises(EvidenceError):subject.validate_request(q)

    def test_gate_roles_and_bound_source_files_cannot_be_substituted(self):
        q=request();q['gate_inputs']['native.xml']['path']=BASE+'/foreign/native.xml'
        with self.assertRaises(EvidenceError):subject.validate_request(q)
        q=request();q['source_jobs']['Branch']=deepcopy(q['source_jobs']['Classic'])
        with self.assertRaises(EvidenceError):subject.validate_request(q)
        q=request();q['runtime_manifest']['sha256']='not-a-hash'
        with self.assertRaises(EvidenceError):subject.validate_request(q)

    def test_legacy_conversion_worker_does_not_silently_use_managed_pool(self):
        q=request();q['resource_policy']='managed_family_v3'
        with self.assertRaises(EvidenceError):subject.validate_request(q)

    def test_floors_quantities_and_boolean_limits_are_not_relaxed(self):
        for key,value in (('native_memory_bytes',True),('native_memory_bytes',4*GIB),
            ('controller_memory_bytes',GIB),('maximum_stage_bytes',8*GIB),
            ('minimum_root_free_bytes',GIB),('minimum_data_free_bytes',GIB),('archive_min_free_bytes',GIB)):
            q=request();q['limits'][key]=value
            with self.subTest(key=key,value=value),self.assertRaises(EvidenceError):subject.validate_request(q)

    def test_whole_attempt_accounts_for_all_admission_Train_and_Test_phases(self):
        q=request();q['limits']['maximum_whole_seconds']=40000
        with self.assertRaisesRegex(EvidenceError,'whole_budget'):subject.validate_request(q)

    def test_admission_is_a_separate_attempt_and_cannot_also_run_Train(self):
        self.assertEqual(subject.validate_request(request('admission'))['operation'],'admission')
        q=request('admission');q['case_subset']=[subject.CASE_IDS[0]]
        with self.assertRaisesRegex(EvidenceError,'separate_admission'):subject.validate_request(q)
        q=request();q['shared_admission']=None
        with self.assertRaises(EvidenceError):subject.validate_request(q)

    def test_small_admission_controller_does_not_relax_full_history_cases(self):
        q=request('admission');q['limits']['controller_memory_bytes']=GIB
        self.assertEqual(subject.validate_request(q)['limits']['controller_memory_bytes'],GIB)
        q['limits']['controller_memory_bytes']=GIB-1
        with self.assertRaisesRegex(EvidenceError,'limit_contract'):subject.validate_request(q)
        q=request();q['limits']['controller_memory_bytes']=GIB
        with self.assertRaisesRegex(EvidenceError,'limit_contract'):subject.validate_request(q)

    def test_original_sixteen_GiB_admission_and_cases_remain_valid(self):
        for operation in ('admission','cases'):
            with self.subTest(operation=operation):
                q=request(operation);before=deepcopy(q)
                self.assertEqual(subject.validate_request(q),before)
                self.assertEqual(q['limits']['controller_memory_bytes'],16*GIB)

    def test_small_admission_root_budget_does_not_relax_full_history_cases(self):
        q=request('admission');q['limits']['maximum_root_new_bytes']=128*1024**2
        self.assertEqual(subject.validate_request(q)['limits']['maximum_root_new_bytes'],128*1024**2)
        q['limits']['maximum_root_new_bytes']-=1
        with self.assertRaisesRegex(EvidenceError,'limit_contract'):subject.validate_request(q)
        q=request();q['limits']['maximum_root_new_bytes']=128*1024**2
        with self.assertRaisesRegex(EvidenceError,'limit_contract'):subject.validate_request(q)

    def test_existing_pool_filename_is_direct_narrow_and_not_a_volume_role(self):
        for name in ('resource-reservations.sqlite3','resource-reservations-GenPsi_aux-20261129.sqlite3'):
            q=request('admission');q['resource_registry']=BASE+'/'+name
            with self.subTest(name=name):self.assertEqual(subject.validate_request(q),q)
        for path in (BASE+'/other.sqlite3',BASE+'/resource-reservations-.sqlite3',
                     BASE+'/resource-reservations-aux.db',BASE+'/resource-reservations-aux.bad.sqlite3',
                     BASE+'/nested/resource-reservations-aux.sqlite3',
                     '/home/user/timelearner-refactor/resource-reservations-aux.sqlite3'):
            q=request('admission');q['resource_registry']=path
            with self.subTest(path=path),self.assertRaisesRegex(EvidenceError,'fixed_matrix'):
                subject.validate_request(q)
        for role in ('volume_registry','root_volume_registry'):
            q=request('admission');q['resource_registry']=BASE+'/resource-reservations-aux.sqlite3'
            q[role]=q['resource_registry']
            with self.subTest(role=role),self.assertRaisesRegex(EvidenceError,'batch_reuse_records'):
                subject.validate_request(q)

    def test_shared_matrix_identity_keeps_controller_and_pool_administrative(self):
        old=subject.validate_request(request('admission'));new=request()
        old_record=deepcopy(old)
        new['resource_registry']=BASE+'/resource-reservations-aux.sqlite3'
        old['limits']['controller_memory_bytes']=GIB
        subject.validate_request(old);subject.validate_request(new)
        self.assertEqual(subject._matrix_input(old),subject._matrix_input(new))
        self.assertEqual(old['resource_registry'],old_record['resource_registry'])
        self.assertNotEqual(old['resource_registry'],new['resource_registry'])
        new['limits']['native_tasks']=64
        self.assertNotEqual(subject._matrix_input(old),subject._matrix_input(new))

    def test_full_admission_worst_budget_is_counted_without_clipping_controls(self):
        q=request('admission');q['limits']['maximum_whole_seconds']=50000
        with self.assertRaisesRegex(EvidenceError,'whole_budget'):subject.validate_request(q)
        q=request();q['case_subset']=list(subject.CASE_IDS);q['limits']['maximum_whole_seconds']=86400
        with self.assertRaisesRegex(EvidenceError,'whole_budget'):subject.validate_request(q)
        q=request();q['limits']['maximum_whole_seconds']=1000000
        with self.assertRaisesRegex(EvidenceError,'whole_budget'):subject.validate_request(q)

    def test_volume_database_is_local_and_new_party_identity_is_explicit(self):
        q=request();q['volume_registry']=DATA+'/resource-reservations.sqlite3'
        with self.assertRaisesRegex(EvidenceError,'batch_reuse_records'):subject.validate_request(q)
        q=request();q['case_subset']=[subject.CASE_IDS[2]]
        self.assertEqual(subject.validate_request(q)['case_subset'],[subject.CASE_IDS[2]])
        q['case_subset']*=2
        with self.assertRaises(EvidenceError):subject.validate_request(q)

    def test_case_subset_may_be_omitted_for_the_single_next_case_default(self):
        q=request();q.pop('case_subset')
        self.assertNotIn('case_subset',subject.validate_request(q))


class ContinuousControllerOwnership(unittest.TestCase):
    def test_opt_in_is_explicit_and_cannot_change_a_legacy_admission_request(self):
        old=request();before=deepcopy(old)
        new=deepcopy(old);new['resource_policy']=subject.CONTINUOUS_CONTROLLER
        self.assertEqual(subject.validate_request(new),new)
        self.assertEqual(subject.stage_demands(old)['memory_bytes'],24*GIB)
        self.assertEqual(subject.stage_demands(new)['memory_bytes'],8*GIB)
        self.assertEqual(subject.stage_demands(new,edit=True)['memory_bytes'],9*GIB)
        self.assertEqual(subject._matrix_input(old),subject._matrix_input(new))
        self.assertEqual(old,before)
        admission=request('admission');admission['resource_policy']=subject.CONTINUOUS_CONTROLLER
        with self.assertRaisesRegex(EvidenceError,'continuous_controller_cases_only'):
            subject.validate_request(admission)

    def fixture(self,base):
        from ..resource_reservations import Reservations
        c=subject.Coordinator.__new__(subject.Coordinator);c.q=request()
        c.q['resource_policy']=subject.CONTINUOUS_CONTROLLER
        c.registry=Reservations(base/'quantity.sqlite3',capacity=dict(slots=2,memory_bytes=25*GIB,disk_bytes=4*GIB))
        c.controller_lease=c.registry.reserve(c.q['job_id']+'-controller',
            [dict(path=str(base/'controller-lane'),access='write')],ttl_seconds=600,
            demands=dict(slots=1,memory_bytes=16*GIB,disk_bytes=0))
        c.leases=[(c.registry,c.controller_lease)];c.retained_primary_leases=[c.controller_lease['token']]
        c.metadata=base;c.mutex=threading.RLock();c.active=base/'native'
        return c

    def test_retained_python_RSS_stays_covered_across_train_edit_and_Test(self):
        # Real ledger transitions, no model/synthetic scientific observations.
        with tempfile.TemporaryDirectory() as folder:
            c=self.fixture(Path(folder));capacity=deepcopy(c.registry.capacity)
            for label,edit in [('Train',False),('conversion',True),('Test',False)]:
                child=c.registry.reserve(label,[dict(path=str(Path(folder)/label),access='write')],
                    ttl_seconds=600,demands=subject.stage_demands(c.q,edit=edit))
                c.leases.append((c.registry,child))
                self.assertEqual(c.registry.inspect()['reserved']['memory_bytes'],(25 if edit else 24)*GIB)
                with patch.object(subject,'_resident_bytes',return_value=3*GIB):
                    c._finish_native_lease(child,Path(folder)/label,closed=True,postprocess=lambda r:r)
                self.assertEqual(c.registry.inspect()['reserved'],dict(slots=1,memory_bytes=16*GIB,disk_bytes=0))
                self.assertEqual(c.retained_primary_leases,[c.controller_lease['token']])
            self.assertEqual(c.registry.capacity,capacity)
            self.assertEqual(c._controller_resident_limit(),16*GIB)

    def test_a_live_or_unknown_native_group_keeps_both_quantities(self):
        with tempfile.TemporaryDirectory() as folder:
            c=self.fixture(Path(folder))
            child=c.registry.reserve('unknown-child',[dict(path=str(Path(folder)/'native'),access='write')],
                demands=subject.stage_demands(c.q));c.leases.append((c.registry,child))
            c._finish_native_lease(child,Path(folder)/'native',closed=False,postprocess=None)
            self.assertEqual(c.registry.inspect()['reserved']['memory_bytes'],24*GIB)
            self.assertIn((c.registry,child),c.leases)

    def test_a_missing_or_released_controller_cannot_authorize_child_release(self):
        with tempfile.TemporaryDirectory() as folder:
            c=self.fixture(Path(folder))
            child=c.registry.reserve('closed-child',[dict(path=str(Path(folder)/'native'),access='write')],
                demands=subject.stage_demands(c.q));c.leases.append((c.registry,child))
            c.registry.release(c.controller_lease['token'],note='Injected ownership loss; metadata fixture only.')
            with self.assertRaisesRegex(EvidenceError,'controller_quantity_changed'):
                c._finish_native_lease(child,Path(folder)/'native',closed=True,postprocess=None)
            self.assertEqual(c.registry.inspect()['reserved']['memory_bytes'],8*GIB)
            c.controller_lease=None
            with self.assertRaisesRegex(EvidenceError,'controller_quantity_missing'):c._require_controller_coverage()

    def test_a_different_controller_demand_cannot_cover_retained_history(self):
        with tempfile.TemporaryDirectory() as folder:
            c=self.fixture(Path(folder));c.q['limits']['controller_memory_bytes']=17*GIB
            with self.assertRaisesRegex(EvidenceError,'controller_quantity_changed'):c._require_controller_coverage()


class DeclaredPatternProtocol(unittest.TestCase):
    def test_bound_eight_pattern_array_is_read_from_exact_file_bytes(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder).resolve(strict=True)/'pattern8.json';rows=patterns();before=deepcopy(rows)
            path.write_text(json.dumps(rows,allow_nan=False),encoding='utf-8')
            record=subject.file_record(path)
            self.assertEqual(subject.load_bound_patterns(record,rows[0]['pattern_isi']),rows)
            self.assertEqual(subject.file_record(path),record);self.assertEqual(rows,before)

    def test_bound_patterns_reject_an_object_instead_of_the_declared_array(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder).resolve(strict=True)/'object.json';rows=patterns()
            path.write_text(json.dumps(dict(patterns=rows),allow_nan=False),encoding='utf-8')
            with self.assertRaises(EvidenceError):
                subject.load_bound_patterns(subject.file_record(path),rows[0]['pattern_isi'])

    def test_bound_patterns_reject_duplicate_keys_NaN_bad_hash_and_changed_bytes(self):
        rows=patterns();target=rows[0]['pattern_isi'];good=json.dumps(rows,allow_nan=False).encode()
        duplicate=good.replace(b'"sample_id": "metadata-pattern-0"',
            b'"sample_id": "metadata-pattern-0", "sample_id": "duplicate"',1)
        nonfinite=deepcopy(rows);nonfinite[1]['pattern_isi'][1]=float('nan')
        bad_hash=deepcopy(rows);bad_hash[1]['pattern_hash']='0'*64
        cases=(('duplicate',duplicate,'duplicate_json_key'),
               ('NaN',json.dumps(nonfinite).encode(),'nonfinite_json_token'),
               ('hash',json.dumps(bad_hash,allow_nan=False).encode(),'eight_pattern_contract'))
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder).resolve(strict=True)
            for name,raw,reason in cases:
                path=root/(name+'.json');path.write_bytes(raw)
                with self.subTest(name=name),self.assertRaisesRegex(EvidenceError,reason):
                    subject.load_bound_patterns(subject.file_record(path),target)
            path=root/'changed.json';path.write_bytes(good);record=subject.file_record(path)
            path.write_bytes(good+b'\n')
            with self.assertRaisesRegex(EvidenceError,'bound_input_changed'):
                subject.load_bound_patterns(record,target)

    def test_eight_rows_keep_exact_target_and_hashes_without_synthetic_waveform(self):
        rows=patterns();before=deepcopy(rows)
        self.assertEqual(subject.validate_patterns(rows,rows[0]['pattern_isi']),before)
        self.assertEqual(rows,before)

    def test_partial_duplicate_relabelled_and_nonfinite_patterns_fail(self):
        edits=(lambda r:r.pop(),lambda r:r.__setitem__(1,deepcopy(r[0])),
               lambda r:r[0].update(label='foil'),lambda r:r[1].update(pattern_hash='0'*64),
               lambda r:r[1]['pattern_isi'].__setitem__(0,float('nan')))
        for edit in edits:
            rows=patterns();target=deepcopy(rows[0]['pattern_isi']);edit(rows)
            with self.assertRaises(EvidenceError):subject.validate_patterns(rows,target)


class TrainingBoundaryEligibility(unittest.TestCase):
    def test_budget_and_unresolved_boundary_tokens_do_not_claim_learning(self):
        for outcome,completed in (('budget_exhausted',False),('search_unresolved',True),('exact',True)):
            e,a=boundary(outcome,completed=completed);result=subject.eligible_training(e,a)
            self.assertEqual(result['source_Train_outcome'],outcome)
            self.assertFalse(result['training_certificate_transferred'])
            self.assertNotIn('trained',result);self.assertNotIn('recognition_success',result)

    def test_explicit_model_tick_stop_can_remain_diagnostic_without_Exact(self):
        e,a=boundary('external_stop',execution='model_tick_budget_exhausted')
        result=subject.eligible_training(e,a)
        self.assertEqual(result['source_native_execution_status'],'model_tick_budget_exhausted')
        self.assertFalse(result['source_completed_boundary'])

    def test_invalid_or_cancelled_Train_and_missing_full_audit_have_no_transfer(self):
        for outcome,status in (('invalid_model','completed'),('invalid_observation','completed'),
                               ('external_stop','cancelled'),('budget_exhausted','training_start_failed')):
            e,a=boundary(outcome,execution=status)
            with self.subTest(outcome=outcome,status=status),self.assertRaises(EvidenceError):subject.eligible_training(e,a)
        e,a=boundary();a.pop('training_audit')
        with self.assertRaises(EvidenceError):subject.eligible_training(e,a)
        e,a=boundary();a['training_audit']['model_revision']='e'*64
        with self.assertRaises(EvidenceError):subject.eligible_training(e,a)

    def test_completion_filename_is_checked_instead_of_guessing_a_source(self):
        e,a=boundary();e['package_path']='train_learned_state.json'
        with self.assertRaises(EvidenceError):subject.eligible_training(e,a)


class SerialControlFlow(unittest.TestCase):
    def test_selected_threshold_requires_confirmation_before_Test(self):
        stages=subject.case_stages('candidate')
        self.assertLess(stages.index('full-audit'),stages.index('conversion'))
        self.assertLess(stages.index('baseline'),stages.index('threshold-candidate'))
        self.assertLess(stages.index('confirmation'),stages.index('frozen-test'))

    def test_valid_negative_calibration_keeps_Test_without_invented_confirmation(self):
        for status in ('nonseparable','unresolved'):
            stages=subject.case_stages(status)
            self.assertEqual(stages[-1],'frozen-test')
            self.assertNotIn('threshold-candidate',stages);self.assertNotIn('confirmation',stages)
        with self.assertRaises(EvidenceError):subject.case_stages('pretend-calibrated')

    def test_each_case_receipt_is_closed_before_next_callback(self):
        trace=[]
        def execute(name):
            trace.append(('execute',name))
            return dict(case=name,status='case_completed',case_attempted=True,scheduling_fixture_only=True)
        def closed(name):trace.append(('closed',name));return True
        rows=subject.serial_cases(subject.CASE_IDS,execute,closed)
        self.assertEqual(len(rows),6)
        self.assertEqual(trace,[item for name in subject.CASE_IDS for item in (('execute',name),('closed',name))])
        self.assertTrue(all(r['scheduling_fixture_only'] for r in rows))
        self.assertTrue(all('metrics' not in r for r in rows))

    def test_live_or_unknown_case_prevents_any_later_case_callback(self):
        trace=[]
        def execute(name):trace.append(name);return dict(case=name,status='case_invalid',case_attempted=True)
        with self.assertRaisesRegex(EvidenceError,'group_not_closed'):
            subject.serial_cases(subject.CASE_IDS,execute,lambda name:False)
        self.assertEqual(trace,[subject.CASE_IDS[0]])

    def test_bad_receipt_or_callback_exception_is_not_relabelled_as_completed(self):
        with self.assertRaisesRegex(EvidenceError,'case_receipt'):
            subject.serial_cases(subject.CASE_IDS,lambda name:dict(case=name,status='native_mock_pass'),lambda name:True)
        def error(name):raise RuntimeError('No phase result')
        with self.assertRaisesRegex(RuntimeError,'No phase result'):
            subject.serial_cases(subject.CASE_IDS,error,lambda name:True)

    def test_default_batch_selects_only_the_next_unexecuted_case(self):
        selected,remaining=subject.batch_cases(request(),[])
        self.assertEqual(selected,[subject.CASE_IDS[0]]);self.assertEqual(remaining,list(subject.CASE_IDS))
        selected,remaining=subject.batch_cases(request(),[dict(case=subject.CASE_IDS[0],status='case_completed',case_attempted=True)])
        self.assertEqual(selected,[subject.CASE_IDS[1]])
        self.assertNotIn(subject.CASE_IDS[0],remaining)

    def test_prior_failed_Train_is_not_automatically_repeated(self):
        q=request();q['case_subset']=[subject.CASE_IDS[0]]
        prior=[dict(case=subject.CASE_IDS[0],status='case_invalid',case_attempted=True)]
        with self.assertRaisesRegex(EvidenceError,'already_attempted'):subject.batch_cases(q,prior)
        with self.assertRaisesRegex(EvidenceError,'prior_case_duplicate'):subject.batch_cases(request(),prior+prior)


class ResourceScopes(unittest.TestCase):
    def test_parent_and_admission_root_claims_share_one_unchanged_volume_pool(self):
        from ..resource_reservations import Reservations,ReservationError
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder)
            for name in ('requests','readbacks'):(base/name).mkdir()
            q=request('admission');q['execution_root']=str(base)
            q['limits']['maximum_root_new_bytes']=128*1024**2
            roots=subject.root_output_roots(q);parent=base/'readbacks'/'StockGenPsi-bootstrap-fixture'
            self.assertEqual(len(roots),37);self.assertTrue(all(not p.exists() for p in roots))
            self.assertTrue(all(not p.is_relative_to(parent) and not parent.is_relative_to(p) for p in roots))
            registry=Reservations(base/'root-volume-reservations.sqlite3',
                capacity=dict(disk_bytes=4*GIB),disk_root=base)
            before=registry.capacity
            bootstrap=registry.reserve('StockGenPsi-bootstrap-fixture',
                [dict(path=str(parent),access='write')],ttl_seconds=600,demands=dict(disk_bytes=32*1024**2))
            try:
                parent.mkdir();(parent/'administrative-owner.json').write_text('{}\n')
                with self.assertRaisesRegex(ReservationError,'resource_conflict'):
                    registry.reserve('StockGenPsi-overlap-rejected',[dict(path=str(parent),access='write')],
                        ttl_seconds=600,demands=dict(disk_bytes=128*1024**2))
                science=registry.reserve(q['job_id']+'-root',
                    [dict(path=str(p),access='write') for p in roots],ttl_seconds=600,
                    demands=subject.root_volume_demand(q['limits']['maximum_root_new_bytes'],
                        dict(disk_bytes=4*GIB),registry.capacity))
                try:
                    state=registry.inspect();held={v['token']:v for v in state['leases'] if v['state']=='held'}
                    self.assertEqual(state['schema_version'],4);self.assertEqual(registry.capacity,before)
                    self.assertEqual(set(held),{bootstrap['token'],science['token']})
                    self.assertEqual(held[bootstrap['token']]['demands'],dict(disk_bytes=32*1024**2))
                    self.assertEqual(held[science['token']]['demands'],dict(disk_bytes=128*1024**2))
                    self.assertEqual(len(held[science['token']]['resources']),37)
                    self.assertEqual(state['reserved'],dict(disk_bytes=160*1024**2))
                    self.assertEqual(state['available'],dict(disk_bytes=4*GIB-160*1024**2))
                finally:
                    registry.release(science['token'],note='Administrative science claim test completed; no native execution.')
                self.assertEqual(registry.inspect()['reserved'],dict(disk_bytes=32*1024**2))
                (parent/'administrative-terminal.json').write_text('{}\n')
            finally:
                registry.release(bootstrap['token'],note='Administrative parent writer test completed after science claim closure.')
            self.assertEqual(registry.inspect()['reserved'],dict(disk_bytes=0))
            self.assertEqual(registry.capacity,before)

    def test_admission_reserves_nine_GiB_and_rejects_smaller_actual_pool(self):
        from ..resource_reservations import Reservations
        with tempfile.TemporaryDirectory() as folder:
            base=Path(folder);metadata=base/'metadata';metadata.mkdir()
            c=subject.Coordinator.__new__(subject.Coordinator);c.q=request('admission')
            c.q['limits']['controller_memory_bytes']=GIB;subject.validate_request(c.q)
            c.guard=lambda:None
            c.volume=Mock(capacity=dict(disk_bytes=4*GIB))
            c.registry=Reservations(base/'resource-reservations-aux.sqlite3',
                capacity=dict(slots=1,memory_bytes=9*GIB,disk_bytes=4*GIB))
            before=c.registry.capacity
            actual_read_text=Path.read_text
            def available_memory(path,*args,**kwargs):
                if path==Path('/proc/meminfo'):return 'MemAvailable: 10485760 kB\n'
                return actual_read_text(path,*args,**kwargs)
            with patch.object(Path,'read_text',new=available_memory):
                lease=c._reserve_native('administrative-admission-quantity',
                    [dict(path=str(metadata),access='write')])
            self.assertEqual(lease['demands'],dict(slots=1,memory_bytes=9*GIB,disk_bytes=128*1024**2))
            self.assertEqual(c.registry.capacity,before)
            self.assertEqual(c.registry.inspect()['reserved']['memory_bytes'],9*GIB)
            c.registry.release(lease['token'],note='administrative quantity test; no native execution')
            c.registry=Reservations(base/'resource-reservations-small.sqlite3',
                capacity=dict(slots=1,memory_bytes=8*GIB,disk_bytes=4*GIB))
            with patch.object(Path,'read_text',new=available_memory):
                with self.assertRaisesRegex(EvidenceError,'quantity_capacity_too_small'):c._wait_capacity()
            self.assertEqual(c.registry.inspect()['leases'],[])

    def test_root_claim_matches_actual_pool_capacity_and_declares_every_edit_directory(self):
        q=request();roots=subject.root_output_roots(q)
        self.assertEqual(len(roots),37);self.assertEqual(len(set(roots)),37)
        self.assertEqual(subject.root_volume_demand(4*GIB,dict(disk_bytes=4*GIB),dict(disk_bytes=4*GIB)),dict(disk_bytes=4*GIB))
        admission=subject.root_admission_bytes(q['limits'],dict(disk_bytes=4*GIB),128*1024**2,archive_same_device=True)
        self.assertEqual(admission,28*GIB+384*1024**2)
        self.assertLess(admission,31506636800)
        self.assertEqual(subject.root_volume_demand(4*GIB,dict(disk_bytes=32*GIB),dict(disk_bytes=4*GIB)),dict(disk_bytes=4*GIB))
        for maximum,root_capacity in ((8*GIB,4*GIB),(4*GIB,8*GIB)):
            with self.assertRaisesRegex(EvidenceError,'root_quantity_capacity'):
                subject.root_volume_demand(maximum,dict(disk_bytes=4*GIB),dict(disk_bytes=root_capacity))
        q['root_volume_registry']=DATA+'/root-volume.sqlite3'
        with self.assertRaisesRegex(EvidenceError,'batch_reuse_records'):subject.validate_request(q)
        q=request();q['execution_root']='/home/user/timelearner-refactor'
        for key,name in (('resource_registry','resource-reservations.sqlite3'),('volume_registry','disk2tb-volume.sqlite3'),
                         ('root_volume_registry','root-volume.sqlite3')):q[key]=q['execution_root']+'/'+name
        with self.assertRaisesRegex(EvidenceError,'limit_contract'):subject.validate_request(q)
        q['limits']['minimum_root_free_bytes']=32*GIB
        subject.validate_request(q)

    def test_scope_specific_floors_and_small_archive_party_are_explicit(self):
        q=request();subject.validate_request(q)
        self.assertEqual(q['limits']['minimum_root_free_bytes'],16*GIB)
        self.assertEqual(q['limits']['minimum_data_free_bytes'],16*GIB)
        self.assertEqual(subject.archive_capacity_required(q['limits']),24*GIB)
        self.assertLess(subject.archive_capacity_required(q['limits']),31609081856)
        self.assertEqual(subject.archive_capacity_required(q['limits'],3*GIB),21*GIB)
        with self.assertRaisesRegex(EvidenceError,'archive_output_ceiling'):
            subject.archive_capacity_required(q['limits'],9*GIB)

    def test_DATA_file_is_reserved_as_parent_reader_and_never_as_local_writer(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);names=('actor','sdk','controls','metadata','runtime','Data2')
            paths={name:root/name for name in names}
            for path in paths.values():path.mkdir()
            source=paths['Data2']/'model.json';source.write_text('{}')
            rows=subject.native_resources(actor=paths['actor'],sdk=paths['sdk'],controls=paths['controls'],
                metadata=paths['metadata'],runtime_directory=paths['runtime'],data_directory=paths['Data2'],source=source)
            self.assertTrue(all(Path(r['path']).is_dir() for r in rows))
            self.assertEqual([r['path'] for r in rows if r['access']=='write'],[str(paths['metadata'])])
            self.assertEqual([r['access'] for r in rows if r['path']==str(paths['Data2'])],['read'])

    def test_whole_retained_output_must_fit_volume_capacity_not_just_stage_size(self):
        self.assertEqual(subject.whole_volume_demand(4*GIB,dict(disk_bytes=4*GIB)),dict(disk_bytes=4*GIB))
        with self.assertRaisesRegex(EvidenceError,'whole_volume_quantity'):
            subject.whole_volume_demand(24*GIB,dict(disk_bytes=4*GIB))


@unittest.skipUnless(os.name=='posix','Production reservation owner identity requires Linux /proc.')
class RootDiskOwnership(unittest.TestCase):
    """Real SQLite/archive byte ownership only; no model or native-run fixture."""
    def coordinator(self,folder):
        from ..resource_reservations import Reservations
        from ..external_archive import ARCHIVE_KIND,DEFAULT_ROOT
        root=Path(folder);base=root/'execution';base.mkdir();archive=root/'archive';archive.mkdir()
        (base/'readbacks').mkdir();(base/'requests').mkdir()
        (archive/'archive.root.json').write_text(json.dumps(dict(kind=ARCHIVE_KIND,schema_version=1,authoritative_root=DEFAULT_ROOT)))
        c=subject.Coordinator.__new__(subject.Coordinator);c.q=request('admission');c.q['execution_root']=str(base)
        c.q['limits'].update(archive_min_free_bytes=1,maximum_archive_new_bytes=1024**2)
        c.base=base;c.archive=archive;c.metadata_roots=subject.root_output_roots(c.q);c.metadata=c.metadata_roots[0]
        c.root_volume=Reservations(base/'root-volume.sqlite3',capacity=dict(disk_bytes=4*GIB),disk_root=base)
        c.root_lease=c.root_volume.reserve(c.q['job_id']+'-root',
            [dict(path=str(p),access='write') for p in c.metadata_roots],demands=dict(disk_bytes=4*GIB))
        c.metadata.mkdir();(c.metadata/'terminal.json').write_text('{"administrative_storage_fixture":true}')
        (c.metadata/'storage-handoff.json').write_text('{"late_metadata":true}')
        source=base/'requests/input.json';source.write_text('{"not_a_scientific_request":true}')
        c.request_record=subject.file_record(source);c.matrix_input_sha256='b'*64
        c.native_roots=[];c.edit_roots=[];c.mutex=threading.RLock();c.guard=lambda:None
        c.leases=[(c.root_volume,c.root_lease)];c.root_release_started=False
        c.archive_published_bytes=0;c.archive_inflight_bytes=0;c.archive_references={};c.archive_started=None
        return c

    def test_archive_failure_preserves_real_root_quantity_claim(self):
        with tempfile.TemporaryDirectory() as folder:
            c=self.coordinator(folder)
            with patch.object(c,'_archive_store',side_effect=EvidenceError('injected archive byte failure')):
                with self.assertRaisesRegex(EvidenceError,'archive byte failure'):c._publish_root_handoff()
            row=c.root_volume.inspect()['leases'][0]
            self.assertEqual(row['state'],'held');self.assertEqual(row['demands'],dict(disk_bytes=4*GIB))
            self.assertFalse(c.root_release_started)

    def test_actual_handoff_includes_late_terminal_and_has_no_later_private_write(self):
        from ..external_archive import resolve
        with tempfile.TemporaryDirectory() as folder:
            c=self.coordinator(folder);before={p.name:subject.file_record(p) for p in c.metadata.iterdir()}
            reference=c._publish_root_handoff();row=c.root_volume.inspect()['leases'][0]
            self.assertEqual(row['state'],'released');self.assertEqual(c.leases,[])
            note=json.loads(row['release_note']);self.assertLessEqual(len(row['release_note']),1024)
            self.assertEqual(note['catalogue_archive_reference'],reference)
            catalogue=subject.load(resolve(reference,c.archive))
            self.assertEqual(set(catalogue['files']),{'root-0/terminal.json','root-0/storage-handoff.json'})
            self.assertEqual(before,{p.name:subject.file_record(p) for p in c.metadata.iterdir()})
            for entry in catalogue['files'].values():
                archived=subject.file_record(resolve(entry['archive_reference'],c.archive))
                self.assertEqual(archived['sha256'],entry['source']['sha256'])
            self.assertIsNone(catalogue['scientific_verdict'])

    def test_private_byte_change_during_archive_blocks_release(self):
        with tempfile.TemporaryDirectory() as folder:
            c=self.coordinator(folder);store=c._archive_store;changed=[False]
            def change_after_store(path):
                receipt=store(path)
                if not changed[0]:
                    Path(path).write_text('changed administrative bytes after archive');changed[0]=True
                return receipt
            with patch.object(c,'_archive_store',side_effect=change_after_store):
                with self.assertRaisesRegex(EvidenceError,'root_changed_during_handoff'):c._publish_root_handoff()
            self.assertEqual(c.root_volume.inspect()['leases'][0]['state'],'held')
            self.assertFalse(c.root_release_started)

    def test_generated_catalogue_metadata_settles_through_the_strict_archive_path(self):
        from ..external_archive import resolve
        with tempfile.TemporaryDirectory() as folder:
            c=self.coordinator(folder);capture=subject.file_record;flaps=[]
            before={p.name:capture(p) for p in c.metadata.iterdir()}
            def changing_metadata(path):
                if Path(path).parent==c.archive/'staging' and len(flaps)<3:
                    flaps.append(str(path));raise RuntimeError('file changed during provenance capture: '+str(path))
                return capture(path)
            with patch.object(subject,'file_record',side_effect=changing_metadata),patch.object(subject.time,'sleep') as pause:
                reference=c._publish_root_handoff()
            self.assertEqual(len(flaps),3);self.assertEqual(pause.call_count,3)
            self.assertEqual(c.generated_catalogue_capture_attempts,4)
            self.assertEqual(c.root_volume.inspect()['leases'][0]['state'],'released')
            self.assertEqual(before,{p.name:capture(p) for p in c.metadata.iterdir()})
            catalogue=subject.load(resolve(reference,c.archive))
            self.assertEqual(set(catalogue['files']),{'root-0/terminal.json','root-0/storage-handoff.json'})
            self.assertEqual(c.archive_inflight_bytes,0)

    def test_generated_catalogue_metadata_retry_is_finite_and_retains_root_on_exhaustion(self):
        with tempfile.TemporaryDirectory() as folder:
            c=self.coordinator(folder);capture=subject.file_record;flaps=[]
            def unstable(path):
                if Path(path).parent==c.archive/'staging':
                    flaps.append(str(path));raise RuntimeError('file changed during provenance capture: '+str(path))
                return capture(path)
            with patch.object(subject,'file_record',side_effect=unstable),patch.object(subject.time,'sleep') as pause:
                with self.assertRaisesRegex(RuntimeError,'file changed during provenance capture'):
                    c._publish_root_handoff()
            self.assertEqual(len(flaps),6);self.assertEqual(pause.call_count,5)
            self.assertEqual(c.root_volume.inspect()['leases'][0]['state'],'held')
            self.assertFalse(c.root_release_started)

    def test_primary_metadata_capture_is_never_retried_as_generated_catalogue(self):
        with tempfile.TemporaryDirectory() as folder:
            c=self.coordinator(folder);capture=subject.file_record;target=c.metadata/'terminal.json'
            def unstable(path):
                if Path(path)==target:raise RuntimeError('file changed during provenance capture: '+str(path))
                return capture(path)
            with patch.object(subject,'file_record',side_effect=unstable),patch.object(subject.time,'sleep') as pause:
                with self.assertRaisesRegex(RuntimeError,'file changed during provenance capture'):
                    c._publish_root_handoff()
            pause.assert_not_called()
            self.assertEqual(c.root_volume.inspect()['leases'][0]['state'],'held')
            self.assertFalse(c.root_release_started)

    def test_changed_generated_catalogue_bytes_are_never_accepted_after_store(self):
        with tempfile.TemporaryDirectory() as folder:
            c=self.coordinator(folder);store=c._archive_store
            def change_after_store(path):
                receipt=store(path)
                if Path(path).parent==c.archive/'staging':Path(path).write_bytes(b'changed generated bytes')
                return receipt
            with patch.object(c,'_archive_store',side_effect=change_after_store),patch.object(subject.time,'sleep') as pause:
                with self.assertRaisesRegex(EvidenceError,'generated_catalogue_bytes_changed'):
                    c._publish_root_handoff()
            pause.assert_not_called()
            self.assertEqual(c.root_volume.inspect()['leases'][0]['state'],'held')
            self.assertFalse(c.root_release_started)

    def test_unrelated_generated_catalogue_failure_is_not_retried(self):
        with tempfile.TemporaryDirectory() as folder:
            c=self.coordinator(folder);store=c._archive_store
            def unrelated_failure(path):
                if Path(path).parent==c.archive/'staging':raise RuntimeError('archive unavailable')
                return store(path)
            with patch.object(c,'_archive_store',side_effect=unrelated_failure),patch.object(subject.time,'sleep') as pause:
                with self.assertRaisesRegex(RuntimeError,'archive unavailable'):c._publish_root_handoff()
            pause.assert_not_called()
            self.assertEqual(c.root_volume.inspect()['leases'][0]['state'],'held')

    def test_release_ack_failure_does_not_write_an_extra_private_receipt(self):
        with tempfile.TemporaryDirectory() as folder:
            c=self.coordinator(folder);before={p.name:subject.file_record(p) for p in c.metadata.iterdir()}
            release=c.root_volume.release
            def lost_ack(token,*,note):release(token,note=note);raise RuntimeError('injected lost COMMIT acknowledgement')
            with patch.object(c.root_volume,'release',side_effect=lost_ack):
                with self.assertRaisesRegex(RuntimeError,'lost COMMIT'):c._publish_root_handoff()
            self.assertTrue(c.root_release_started)
            self.assertEqual(c.root_volume.inspect()['leases'][0]['state'],'released')
            self.assertEqual(before,{p.name:subject.file_record(p) for p in c.metadata.iterdir()})

    def test_run_exception_after_unknown_release_commit_does_not_create_root_failure_file(self):
        from .. import owned_python_job
        with tempfile.TemporaryDirectory() as folder:
            c=self.coordinator(folder)
            (c.metadata/'terminal.json').rename(c.metadata/'administrative-input.json')
            subject._write(c.metadata/'owner.json',dict(administrative_fixture='root_release_error_path_only'))
            c.admission=lambda:{};c.actor_before={};c.prior_rows=[];c.selected=[];c.retained_primary_leases=[]
            c.shared_admission=c.request_record;c.postprocessing_elapsed=0.;c.errors=[]
            c.stop_event=threading.Event();c.monitor=Mock()
            c._publish_primary=lambda:subject.file_record(c.metadata/'storage-handoff.json')
            release=c.root_volume.release
            def lost_ack(token,*,note):release(token,note=note);raise RuntimeError('injected lost COMMIT acknowledgement')
            with patch.object(owned_python_job,'_source_snapshot',return_value={}),\
                 patch.object(c.root_volume,'release',side_effect=lost_ack):
                with self.assertRaisesRegex(RuntimeError,'lost COMMIT'):c.run()
            self.assertTrue((c.metadata/'terminal.json').is_file())
            self.assertFalse((c.metadata/'failure.json').exists())
            self.assertEqual(c.root_volume.inspect()['leases'][0]['state'],'released')


class ReservationFailureControlFlow(unittest.TestCase):
    """Inject only administrative failure before any native execution."""
    def test_atomic_reserve_failure_through_execute_run_case_native_leaves_cell_unexecuted(self):
        from .. import native_pipeline_worker,owned_python_job,runtime
        from ..resource_reservations import ReservationError
        for reason in ('reservation_capacity_exhausted','reservation_resource_conflict'):
            with self.subTest(reason=reason),tempfile.TemporaryDirectory() as folder:
                root=Path(folder);c=subject.Coordinator.__new__(subject.Coordinator)
                c.q=request();c.sdk=root/'sdk';c.controls=root/'controls';c.metadata=root/'metadata';c.output=root/'Data2'
                for path in (c.sdk,c.controls,c.metadata,c.output,root/'runtime'):path.mkdir()
                c.runtime=dict(executable=dict(path=str(root/'runtime/console')),runtime_fingerprint='c'*64,
                               source_closure={'administrative_fixture':'no_native_execution'})
                c.actor_before={'administrative_fixture':'read-only-source-snapshot'}
                c.job_paths={subject.CASE_IDS[0]:c.controls/'not-executed-job.json'}
                c.native_roots=[];c.edit_roots=[];c.leases=[];c.active=None;c.mutex=threading.RLock()
                c.guard=lambda:None;c._wait_capacity=lambda:dict(slots=1,memory_bytes=24*GIB,disk_bytes=128*1024**2)
                def exhausted():raise EvidenceError('stock_psi_capacity_wait_exhausted')
                c._capacity_pause=exhausted
                class FailingRegistry:
                    calls=0
                    def reserve(self,*args,**kwargs):
                        self.calls+=1;raise ReservationError(reason)
                c.registry=FailingRegistry()
                with patch.object(owned_python_job,'_source_snapshot',return_value=c.actor_before),\
                     patch.object(runtime,'source_closure',return_value=c.runtime['source_closure']),\
                     patch.object(native_pipeline_worker,'run_job') as runner:
                    row=c.execute_case(subject.CASE_IDS[0],{})
                runner.assert_not_called();self.assertEqual(c.registry.calls,1)
                self.assertEqual(row['status'],'operational_preparation_error')
                self.assertFalse(row['case_attempted']);self.assertTrue(row['cell_unexecuted'])
                self.assertIsNone(row['Train_launch_receipt']);self.assertEqual(c.leases,[])
                self.assertEqual(subject.batch_cases(request(),[row])[0],[subject.CASE_IDS[0]])

    def test_atomic_capacity_race_retries_the_reservation_without_a_native_run(self):
        from ..resource_reservations import ReservationError
        c=subject.Coordinator.__new__(subject.Coordinator);events=[]
        c._wait_capacity=lambda:dict(slots=1,memory_bytes=24*GIB,disk_bytes=128*1024**2)
        c.guard=lambda:events.append('guard');c._capacity_pause=lambda:events.append('bounded-pause')
        class RacingRegistry:
            calls=0
            def reserve(self,*args,**kwargs):
                self.calls+=1
                if self.calls==1:raise ReservationError('reservation_capacity_exhausted')
                return dict(token='administrative-reservation-fixture-only')
        c.registry=RacingRegistry()
        lease=c._reserve_native('administrative-race',[])
        self.assertEqual(c.registry.calls,2);self.assertEqual(events,['guard','bounded-pause'])
        self.assertEqual(lease,dict(token='administrative-reservation-fixture-only'))
        self.assertNotIn('native_execution_verified',lease)

    def test_preparation_error_stops_party_but_keeps_the_cell_selectable(self):
        name=subject.CASE_IDS[0];calls=[]
        def execute(value):
            calls.append(value)
            return dict(case=value,status='operational_preparation_error',case_attempted=False)
        rows=subject.serial_cases(subject.CASE_IDS,execute,lambda value:True)
        self.assertEqual(calls,[name]);self.assertEqual(subject.batch_cases(request(),rows)[0],[name])

    def test_postprocessing_callback_failure_clears_deadline_and_charges_elapsed_time(self):
        c=subject.Coordinator.__new__(subject.Coordinator);c.q=request();c.mutex=threading.RLock()
        c.phase_deadline=None;c.postprocessing_started=None;c.postprocessing_pending=None;c.postprocessing_elapsed=0.
        c.guard=lambda:None
        def callback(_):
            self.assertIsNotNone(c.phase_deadline)
            raise RuntimeError('administrative postprocessing exception; no model fixture')
        with patch.object(subject.time,'monotonic',side_effect=[100.,103.]),\
             self.assertRaisesRegex(RuntimeError,'administrative postprocessing exception'):
            c._postprocess(callback,None)
        self.assertEqual(c.postprocessing_elapsed,3.)
        self.assertIsNone(c.phase_deadline);self.assertIsNone(c.postprocessing_started)
