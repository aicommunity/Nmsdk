"""Join serialized full cases and lifecycle counterexamples; no Native replay."""
import copy
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET

from Scripts.StructTrain.AxoneTimeLearner.native23_closed_composition import (
    CALIBRATION, EXPECTED, GROUPS, OWN_FEEDBACK, PROJECTION, SUITES,
    audit_cases, audit_lifecycle, declaration, junit_cases)
from Scripts.StructTrain.AxoneTimeLearner.test_native23_calibration_reading import files as cal_files
from Scripts.StructTrain.AxoneTimeLearner.test_native23_own_feedback_case_reading import fixture as own_files
from Scripts.StructTrain.AxoneTimeLearner.test_scoped_native_process_reading import fixture as process_fixture
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity, digest_json


def policy():
    return dict(expected_test_ids=list(EXPECTED),
        test_groups={g:[s+'.'+n for n in names] for g,s,names in
            zip(GROUPS,SUITES,(PROJECTION,CALIBRATION,OWN_FEEDBACK))},
        native_limits=dict(memory_bytes=6*1024**3,maximum_processes=16,maximum_wall_seconds=28800),
        compiled_test_root='9475c9f5406d809cd0c29889cdd97baacafb2674',
        compiled_test_pulse='7e24d4f51883000d89be211dd0a5af9cdea19ef5',
        compiled_test_bin='27ff560bdefb4a0a8a59b607efb66f64ffefc3c3',
        compiled_base_root='686dbaf1267f2844f9eab939038617f0e9f7ae5c',
        automatic_native_retry_allowed=False,full_P8_accepted=False,potential_units='arbitrary_model_units',
        attempt_id='native23-fixture',runtime_manifest=dict(path=r'E:\metadata\runtime.json'))


def xml(path, *, failed=(), omitted=(), skipped=(), extra=()):
    names = [name for name in EXPECTED if name not in omitted]+list(extra)
    root = ET.Element('testsuites',tests=str(len(names)),failures=str(len(failed)),errors='0',disabled='0')
    for full in names:
        suite,name = full.split('.')
        case = ET.SubElement(root,'testcase',classname=suite,name=name,status='run',result='completed')
        if full in failed:ET.SubElement(case,'failure').text='retained assertion failure'
        if full in skipped:ET.SubElement(case,'skipped')
    ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)


def case_files():
    data,csvs = {},{}
    for name,n in zip(CALIBRATION[:5],(1,2,4,8,16)):
        prefix = SUITES[1]+'/'+name+'/'
        data.update({prefix+key:value for key,value in cal_files(n).items()})
    mutated = cal_files(2)
    prefix = SUITES[1]+'/'+CALIBRATION[6]+'/'
    data.update({prefix+key:value for key,value in mutated.items() if key!='joint-calibration-summary.json'})
    for name in OWN_FEEDBACK:
        values,rows = own_files(name)
        prefix = SUITES[2]+'/'+name+'/'
        data.update({prefix+key:value for key,value in values.items()})
        csvs.update({prefix+key:value for key,value in rows.items()})
    return data,csvs


def lifecycle(path, *, failed=False):
    fixture = process_fixture()
    p = policy()
    runtime = fixture['runtime']
    runtime.update(source_closure=dict(root=dict(head=p['compiled_base_root'])),
                   app_ini=dict(path=r'E:\runtime\Test.ini',size=1,sha256='a'*64),
                   compiler=dict(path=r'C:\tools\cl.exe',size=1,sha256='c'*64),
                   resolved_libraries=[],loaded_process_files=None)
    runtime['runtime_identity'] = runtime_content_identity(runtime)
    runtime['runtime_fingerprint'] = p['runtime_fingerprint'] = digest_json(runtime['runtime_identity'])
    fixture['identity']['runtime_fingerprint'] = runtime['runtime_fingerprint']
    fixture['request']['runtime'] = copy.deepcopy(runtime)
    fixture['request']['arguments'][0] = '--gtest_filter='+':'.join(EXPECTED)
    fixture['specification']['expected_test_ids'] = list(EXPECTED)
    process = fixture['process']
    process.update(validity='valid',runtime_provenance='loaded_files_captured',cooperative_capture='completed')
    if failed:process.update(execution='process_error',returncode=1)
    xml(path,failed=(EXPECTED[-1],) if failed else ())
    inventory = audit_junit(path,list(EXPECTED),full_names=True)
    identity = fixture['identity']
    ready = dict(kind='native_runtime_capture_ready',schema_version=2,pid=identity['pid'],
                 creation_filetime=identity['creation_filetime'])
    limits = dict(flags=0x2000|0x200|0x8,memory_bytes=6*1024**3,maximum_processes=16)
    document = dict(kind='axone_server15_native_gate',finished=True,complete=True,expected_cases=23,
        selected_test_id=None,partition='all',execution_node='AQUA3060',native_launch_consumed=True,
        full_P8_accepted=False,native_process=copy.deepcopy(process),runtime_fingerprint=p['runtime_fingerprint'],
        native_checks_passed=not failed,models_executed=None if failed else True,gate=dict(inventory=inventory))
    records = dict(runtime=runtime,process=process,identity=identity,request=fixture['request'],
        specification=fixture['specification'],limits_before=copy.deepcopy(limits),limits_after=copy.deepcopy(limits),
        ready=ready,ack={**ready,'kind':'native_runtime_capture_ack'},boundary=[runtime['executable']],
        loaded=[runtime['executable']],document=document)
    witness = dict(kind='axone_independent_native_kernel_witness',schema_version=1,
        attempt_id=p['attempt_id'],runtime_fingerprint=p['runtime_fingerprint'],observed_from_live_kernel_handle=True,
        pid=identity['pid'],creation_filetime=identity['creation_filetime'])
    return p,records,dict(witness=witness,gate_directory=fixture['gate_directory'],
                          source_root=fixture['source_root'],junit_path=path)


class ClosedNative23CompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.values,cls.csvs = case_files()

    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name)/'native.xml'
        xml(self.path)

    def audit(self,values=None,csvs=None):
        values = self.values if values is None else values
        csvs = self.csvs if csvs is None else csvs
        return audit_cases(policy(),list(values)+list(csvs),values.__getitem__,csvs.__getitem__,junit_cases(self.path))

    def test_all_23_with_every_cal_scale_and_all_three_own_cases(self):
        result = self.audit()
        self.assertEqual(len(result['cases']),23)
        self.assertTrue(result['all_case_expectations_met'])
        self.assertTrue(result['physical_reading_complete'])
        self.assertFalse(result['scientific_classification_evaluated'])
        self.assertFalse(result['raw_hashes_verified_by_this_component'])
        self.assertEqual(sum(r.get('reading',{}).get('physical_training_windows',0) for r in result['cases']),30)

    def test_failed_cpp_case_does_not_discard_full_physical_reading(self):
        xml(self.path,failed=(EXPECTED[-1],))
        result = self.audit()
        self.assertTrue(result['physical_reading_complete'])
        self.assertFalse(result['all_case_expectations_met'])
        self.assertFalse(result['cases'][-1]['native_assertion_passed'])
        self.assertEqual(result['cases'][-1]['original_junit']['failures'],['retained assertion failure'])

    def test_missing_case_with_no_files_is_unknown_execution(self):
        xml(self.path,omitted=(EXPECTED[0],))
        row = self.audit()['cases'][0]
        self.assertIsNone(row['native_assertion_passed'])
        self.assertEqual(row['execution_evidence'],'execution_not_established')
        self.assertEqual(row['reading']['evidence_scope'],'cpp_junit_only')

    def test_corrupt_cal_does_not_prevent_later_own_case_reading(self):
        values = dict(self.values)
        key = SUITES[1]+'/'+CALIBRATION[0]+'/joint-calibration-summary.json'
        values[key] = {}
        result = self.audit(values)
        self.assertFalse(result['physical_reading_complete'])
        self.assertIn('physical_reading_error',result['cases'][12])
        self.assertTrue(result['cases'][-1]['physical_reading_complete'])

    def test_measured_negative_active_feedback_is_not_promoted_by_cpp_pass(self):
        values,csvs = dict(self.values),dict(self.csvs)
        v,c = own_files(OWN_FEEDBACK[1],emit=False)
        prefix = SUITES[2]+'/'+OWN_FEEDBACK[1]+'/'
        values.update({prefix+k:x for k,x in v.items()});csvs.update({prefix+k:x for k,x in c.items()})
        result = self.audit(values,csvs)
        self.assertTrue(result['physical_reading_complete'])
        self.assertFalse(result['own_feedback_controls_all_met'])
        self.assertFalse(result['all_case_expectations_met'])

    def test_unassigned_and_projection_artifacts_are_explicit_failures(self):
        for key in ('unknown/file.json',SUITES[0]+'/'+PROJECTION[0]+'/unexpected.json'):
            values = {**self.values,key:{}}
            result = self.audit(values)
            self.assertFalse(result['physical_reading_complete'])
            self.assertTrue(result['unassigned_artifacts'] or 'physical_reading_error' in result['cases'][0])

    def test_source_roster_or_limit_changes_are_rejected(self):
        for key,value in (('expected_test_ids',list(reversed(EXPECTED))),('native_limits',{}),
                          ('potential_units','volts'),('compiled_test_root','a'*40)):
            p = policy();p[key] = value
            with self.subTest(key=key),self.assertRaises((ValueError,KeyError)):
                declaration(p)

    def test_path_escape_and_duplicate_inventory_rejected(self):
        for names in (['../file.json'],['C:/file.json'],['a\\b'],['a//b'],['a/a/a','a/a/a']):
            with self.subTest(names=names),self.assertRaises(ValueError):
                audit_cases(policy(),names,lambda _:None,lambda _:None,junit_cases(self.path))

    def test_skipped_duplicate_and_foreign_junit_never_pass(self):
        for kwargs in (dict(skipped=(EXPECTED[0],)),dict(extra=(EXPECTED[0],)),dict(extra=('Foreign.Case',))):
            xml(self.path,**kwargs)
            result = self.audit()
            self.assertFalse(result['original_cpp_assertions_all_passed'])

    def test_missing_or_malformed_xml_retains_unknown_and_still_reads_artifacts(self):
        for raw in (None,b'<testsuites><testcase'):
            if self.path.exists():self.path.unlink()
            if raw is not None:self.path.write_bytes(raw)
            result = self.audit()
            self.assertTrue(result['physical_reading_complete'])
            self.assertFalse(result['all_case_expectations_met'])
            self.assertTrue(all(row['native_assertion_passed'] is None for row in result['cases']))

    def test_complete_scoped_lifecycle_binds_all_23_and_external_witness(self):
        p,r,k = lifecycle(self.path)
        result = audit_lifecycle(p,r,**k)
        self.assertTrue(result['engineering_process_accepted'])
        self.assertFalse(result['archive_integrity_verified_by_this_component'])
        self.assertFalse(result['physical_cases_read_by_this_component'])

    def test_failed_lifecycle_preserves_models_unknown_and_closed_accounting(self):
        p,r,k = lifecycle(self.path,failed=True)
        result = audit_lifecycle(p,r,**k)
        self.assertTrue(result['execution_junit_consistent'])
        self.assertIsNone(result['original_models_executed'])
        self.assertFalse(result['engineering_process_accepted'])

    def test_external_witness_cannot_be_inferred_from_matching_process_json(self):
        for key,value in (('pid',322),('creation_filetime','134412345678901233'),
                          ('observed_from_live_kernel_handle',False),('attempt_id','other')):
            p,r,k = lifecycle(self.path);k['witness'][key] = value
            with self.subTest(key=key),self.assertRaises(ValueError):audit_lifecycle(p,r,**k)

    def test_actual_before_and_after_job_limits_both_checked(self):
        for name in ('limits_before','limits_after'):
            p,r,k = lifecycle(self.path);r[name]['maximum_processes'] = 8
            with self.subTest(name=name),self.assertRaises(ValueError):audit_lifecycle(p,r,**k)

    def test_missing_capture_is_incomplete_not_replaced_by_passed_junit(self):
        p,r,k = lifecycle(self.path);r['ack'] = {}
        result = audit_lifecycle(p,r,**k)
        self.assertFalse(result['capture']['complete'])
        self.assertTrue(result['junit']['all_tests_passed'])
        self.assertFalse(result['engineering_process_accepted'])

    def test_runtime_identity_and_original_process_cannot_be_rebound(self):
        for mutate in (lambda r:r['runtime']['build_flags'].update(new_flag=True),
                       lambda r:r['document']['native_process'].update(returncode=1)):
            p,r,k = lifecycle(self.path);mutate(r)
            with self.subTest(),self.assertRaises(ValueError):audit_lifecycle(p,r,**k)

    def test_producer_cannot_relabel_failed_assertion_as_passed(self):
        p,r,k = lifecycle(self.path,failed=True);r['document']['native_checks_passed'] = True
        with self.assertRaises(ValueError):audit_lifecycle(p,r,**k)
