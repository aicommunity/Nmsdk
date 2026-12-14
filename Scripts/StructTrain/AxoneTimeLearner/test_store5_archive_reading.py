"""New Store5 cross-document counterexamples; no Native/model execution."""
import copy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import xml.etree.ElementTree as ET

from Scripts.StructTrain.AxoneTimeLearner import store5_archive_reading as reader
from Scripts.StructTrain.AxoneTimeLearner import test_durable_store_case_reading as stored_fixture
from Scripts.StructTrain.AxoneTimeLearner.test_scoped_native_process_reading import fixture as process_fixture
from Scripts.StructTrain.AxoneTimeLearner.test_durable_arbor_store_reading import encoded
from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity, digest_json


def policy():
    return dict(kind='axone_durable_store_first_actual_native_protocol',schema_version=1,first_actual_store5=True,
        attempt_id='durable-store5-d497-112ae76f-n15-01',case_id='durable_store5_first_actual',
        expected_test_ids=list(reader.EXPECTED),test_groups=dict(declaration=list(reader.EXPECTED[:3]),
            durable_observation=list(reader.EXPECTED[3:])),
        native_limits=dict(memory_bytes=6*1024**3,maximum_processes=16,maximum_wall_seconds=28800),
        compiled_base_root='686dbaf1267f2844f9eab939038617f0e9f7ae5c',
        compiled_test_root='112ae76f7060d37495817857adb3788f85b68e6f',
        compiled_test_pulse='d49712ed16573205f2a53e7b7af88312f5d8dd46',
        compiled_test_bin='d7d12a1a74c652fad040ebfeba642381ce338b38',
        automatic_native_retry_allowed=False,full_P8_accepted=False,potential_units='arbitrary_model_units',
        runtime_manifest=dict(path=r'E:\metadata\runtime.json'),runtime_fingerprint='f'*64,artifact_proof={})


def xml(path,*,failed=(),omitted=(),extra=()):
    root = ET.Element('testsuites',tests=str(len(reader.EXPECTED)-len(omitted)+len(extra)),
                      failures=str(len(failed)),errors='0',disabled='0')
    for full in [n for n in reader.EXPECTED if n not in omitted]+list(extra):
        suite,name = full.split('.')
        case = ET.SubElement(root,'testcase',classname=suite,name=name,status='run',result='completed')
        if full in failed:ET.SubElement(case,'failure').text = 'original negative'
    ET.ElementTree(root).write(path,encoding='utf-8',xml_declaration=True)


def lifecycle(base,failed=False):
    base.mkdir();gate = base/'gate';gate.mkdir();process_dir = gate/'process';process_dir.mkdir()
    fixture = process_fixture();p = policy()
    runtime = fixture['runtime']
    runtime.update(source_closure=dict(root=dict(head=p['compiled_base_root'])),
        app_ini=dict(path=r'E:\runtime\Test.ini',size=1,sha256='a'*64),
        compiler=dict(path=r'C:\tools\cl.exe',size=1,sha256='c'*64),
        resolved_libraries=[],loaded_process_files=None)
    runtime['runtime_identity'] = runtime_content_identity(runtime)
    runtime['runtime_fingerprint'] = p['runtime_fingerprint'] = digest_json(runtime['runtime_identity'])
    identity = fixture['identity'];identity['runtime_fingerprint'] = runtime['runtime_fingerprint']
    identity_path = process_dir/'owned-process.json';identity_path.write_bytes(encoded(identity))
    request = fixture['request'];request['runtime'] = copy.deepcopy(runtime)
    request['arguments'] = ['--gtest_filter='+':'.join(reader.EXPECTED),'--gtest_output=xml:'+str(gate/'native.xml'),
                            '--timelearner-capture-directory',str(process_dir)]
    spec = fixture['specification'];spec['expected_test_ids'] = list(reader.EXPECTED)
    process = fixture['process'];process.update(validity='valid',runtime_provenance='loaded_files_captured',
                                              cooperative_capture='completed')
    if failed:process.update(execution='process_error',returncode=1)
    xml(gate/'native.xml',failed=(reader.EXPECTED[-1],) if failed else ())
    inventory = audit_junit(gate/'native.xml',list(reader.EXPECTED),full_names=True)
    ready = dict(kind='native_runtime_capture_ready',schema_version=2,pid=identity['pid'],
                 creation_filetime=identity['creation_filetime'])
    limits = dict(flags=0x2000|0x200|0x8,memory_bytes=6*1024**3,maximum_processes=16)
    document = dict(kind='axone_server15_native_gate',finished=True,complete=True,expected_cases=5,
        selected_test_id=None,partition='all',execution_node='AQUA3060',native_launch_consumed=True,
        first_actual_store5=True,full_P8_accepted=False,native_process=copy.deepcopy(process),
        runtime_fingerprint=p['runtime_fingerprint'],native_checks_passed=not failed,
        models_executed=None if failed else True,gate=dict(inventory=inventory))
    records = dict(runtime=runtime,process=process,identity=identity,request=request,specification=spec,
        limits_before=copy.deepcopy(limits),limits_after=copy.deepcopy(limits),ready=ready,
        ack={**ready,'kind':'native_runtime_capture_ack'},boundary=[runtime['executable']],
        loaded=[runtime['executable']],document=document)
    witness = dict(kind='axone_independent_native_kernel_witness',schema_version=1,attempt_id=p['attempt_id'],
        runtime_fingerprint=p['runtime_fingerprint'],observed_from_live_kernel_handle=True,requested_access=0x101000,
        process_owned_by_observer=False,models_executed_by_observer=False,native_repeated=False,full_P8_accepted=False,
        pid=identity['pid'],creation_filetime=identity['creation_filetime'],declared_job_name=identity['job_name'],
        native_identity_record=dict(path=str(identity_path),**reader.record(identity_path)))
    return p,records,dict(witness=witness,gate_directory=str(gate),source_root=fixture['source_root'],
                          junit_path=gate/'native.xml')


def sources(base):
    base.mkdir();p = policy();blobs = {};rows = []
    names = ('run-store-native417.py','native_test_extension.py','archive_sealer.py',
             'runtime_backend_binding.py','launch-store417-preflight.py','Register-AxoneOwnedPipeline.ps1')
    for name in names:
        raw = ('fixture '+name).encode();workspace = 'fixture/'+name
        record = dict(bytes=len(raw),sha256=reader.hashlib.sha256(raw).hexdigest())
        rows.append(dict(name=name,workspace_path=workspace,**record))
        blobs[('',reader.NATIVE_ROOT,workspace)] = raw
        if name in names[:4]:(base/('execution-source-'+name)).write_bytes(raw)
    for name in ('execution-source-protocol.json','source-protocol.json'):(base/name).write_bytes(encoded(p))
    policy_path = 'fixture/policy.json';blobs[('Bin',reader.NATIVE_BIN,policy_path)] = encoded(p)
    own = dict(root_commit=reader.NATIVE_ROOT,bin_commit=reader.NATIVE_BIN,files=rows,
        workspace_path=rows[0]['workspace_path'],entry_record={k:rows[0][k] for k in ('bytes','sha256')},
        policy_record=reader.record(base/'execution-source-protocol.json'),policy_workspace_path=policy_path)
    (base/'execution-source-source.json').write_bytes(encoded(own))
    return p,blobs


def claim(base):
    base.mkdir();p = policy()
    (base/'execution-source-protocol.json').write_bytes(encoded(p))
    ticket_path = base/'ticket.json';ticket_path.write_bytes(encoded(dict(token='fixture-only')))
    ticket = dict(path=str(ticket_path),**reader.record(ticket_path))
    admission = dict(ticket=dict(token='fixture-only'),ticket_record=reader.record(ticket_path))
    value = dict(kind='axone_durable_store_first_actual_native_claim',schema_version=1,
        **{k:p[k] for k in ('attempt_id','case_id','compiled_base_root','compiled_test_root','compiled_test_pulse',
            'compiled_test_bin','runtime_manifest','runtime_fingerprint','artifact_proof','expected_test_ids',
            'test_groups','native_limits')},producer_root=reader.NATIVE_ROOT,automatic_native_retry_allowed=False,
        potential_units='arbitrary_model_units',policy_record=reader.record(base/'execution-source-protocol.json'),
        capacity_admission=admission)
    path = base/'permanent.json';path.write_bytes(encoded(value))
    (base/'first-native-claim.json').write_bytes(encoded(value))
    document = dict(producer_root=reader.NATIVE_ROOT,first_native_claim_record=reader.record(path),
        policy_record=value['policy_record'],capacity_admission=admission,capacity_ticket=ticket)
    return p,path,document


class Store5ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory();self.base = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def test_exact_five_case_declaration_cannot_accept_native23_or_other_build(self):
        self.assertEqual(reader.declaration(policy()),list(reader.EXPECTED))
        for key,bad in (('expected_test_ids',list(reversed(reader.EXPECTED))),('compiled_test_root','a'*40),
                        ('native_limits',{}),('potential_units','volts')):
            p = policy();p[key] = bad
            with self.assertRaises((ValueError,KeyError)):reader.declaration(p)

    def test_reconstructs_every_source_pulse_and_partial_right_censoring(self):
        for signal,events in (([0,1,1,0],[dict(onset_tick=1,end_tick=3,peak=1.,right_censored=False)]),
                              ([0,1,1],[dict(onset_tick=1,end_tick=3,peak=1.,right_censored=True)]),([0,0],[])):
            joint = dict(samples=len(signal),source_events=events)
            native = [dict(samples=[dict(stimulus=x) for x in signal])]*2
            self.assertTrue(reader.source_waveform(joint,native)['pulse_extents_and_censoring_reconstructed'])

    def test_same_onset_but_wrong_width_peak_or_censoring_is_rejected(self):
        original = dict(onset_tick=1,end_tick=3,peak=1.,right_censored=False)
        for key,bad in (('end_tick',2),('peak',2.),('right_censored',True)):
            event = dict(original);event[key] = bad
            with self.assertRaisesRegex(ValueError,'waveform_disagreement'):
                reader.source_waveform(dict(samples=4,source_events=[event]),
                    [dict(samples=[dict(stimulus=x) for x in (0,1,1,0)])])

    def test_individual_receiver_cannot_supply_a_different_source_waveform(self):
        joint = dict(samples=3,source_events=[])
        with self.assertRaisesRegex(ValueError,'waveform_disagreement'):
            reader.source_waveform(joint,[dict(samples=[dict(stimulus=0)]*3),
                                          dict(samples=[dict(stimulus=x) for x in (0,1,0)])])

    def test_five_junit_cases_preserve_negative_and_missing_evidence(self):
        path = self.base/'native.xml';xml(path,failed=(reader.REOPEN,),omitted=(reader.PARTIAL,))
        result = reader.junit_cases(path)
        self.assertFalse(result['rows'][reader.REOPEN][0]['passed'])
        self.assertEqual(result['missing'],[reader.PARTIAL])
        self.assertEqual(result['observed'],4)

    def test_duplicate_unexpected_and_malformed_junit_are_not_green(self):
        path = self.base/'native.xml';xml(path,extra=(reader.EXPECTED[0],'Other.Test'))
        result = reader.junit_cases(path)
        self.assertEqual(result['duplicates'],[reader.EXPECTED[0]])
        self.assertEqual(result['unexpected'],['Other.Test'])
        path.write_bytes(b'<bad');self.assertTrue(reader.junit_cases(path)['parse_error'])

    def test_original_git_source_binding_does_not_invent_archived_metadata_helpers(self):
        base = self.base/'sources';p,blobs = sources(base)
        result = reader.execution_sources(base,p,lambda *key:blobs[key],lambda *_:reader.NATIVE_BIN)
        self.assertEqual(result['archived_source_files_checked'],4)
        self.assertFalse(result['metadata_only_files_claimed_as_archived'])
        self.assertFalse((base/'execution-source-Register-AxoneOwnedPipeline.ps1').exists())

    def test_replaced_original_controller_bytes_rejected(self):
        base = self.base/'sources';p,blobs = sources(base)
        (base/'execution-source-run-store-native417.py').write_bytes(b'replacement')
        with self.assertRaisesRegex(ValueError,'controller_blob'):
            reader.execution_sources(base,p,lambda *key:blobs[key],lambda *_:reader.NATIVE_BIN)

    def test_permanent_claim_is_bound_to_copied_bytes_and_exact_ticket(self):
        base = self.base/'claim';p,path,document = claim(base)
        self.assertEqual(reader.claim_binding(base,p,path,document)['producer_root'],reader.NATIVE_ROOT)
        path.write_bytes(path.read_bytes()+b'\n')
        with self.assertRaisesRegex(ValueError,'claim_bytes'):reader.claim_binding(base,p,path,document)

    def test_actual_lifecycle_preserves_failed_junit_without_promotion(self):
        for failed in (False,True):
            p,records,kwargs = lifecycle(self.base/str(failed),failed)
            result = reader.audit_lifecycle(p,records,**kwargs)
            self.assertIs(result['engineering_process_accepted'],not failed)
            self.assertIs(result['original_native_checks_passed'],not failed)
            self.assertIs(result['original_models_executed'],None if failed else True)

    def test_forged_external_kernel_scope_and_reused_pid_rejected(self):
        p,records,kwargs = lifecycle(self.base/'lifecycle')
        for key,bad in (('requested_access',0x1fffff),('process_owned_by_observer',True),('pid',322)):
            changed = copy.deepcopy(kwargs);changed['witness'][key] = bad
            with self.assertRaises(ValueError):reader.audit_lifecycle(p,records,**changed)

    def test_full_case_reading_rejects_onset_only_fixture_and_accepts_exact_pulse_width(self):
        for exact in (False,True):
            native = self.base/str(exact);native.mkdir();probe = native/'AxoneNativeProbe';probe.mkdir()
            original = stored_fixture.cal_fixture
            def packets(n):
                data = original(n)
                if exact:
                    for key,rows in data.items():
                        if not key.startswith('joint-cal-Characterization_'):continue
                        for row in rows:
                            ticks = [20,180 if row['sample_id']=='target0' else 220]
                            for tick,frame in enumerate(row['samples']):
                                frame['stimulus'] = int(any(t <= tick < t+2 for t in ticks))
                return data
            with patch.object(stored_fixture,'cal_fixture',packets):
                stored_fixture.reopen_fixture(probe/reader.REOPEN.split('.')[1])
                stored_fixture.partial_fixture(probe/reader.PARTIAL.split('.')[1])
            path = native/'native.xml';xml(path);junit = reader.junit_cases(path)
            # JUnit is a gate artifact, not part of the native scientific scope.
            names = [name for name in stored_fixture.files(native) if name != 'native.xml']
            external_xml = self.base/('junit-'+str(exact)+'.xml');path.rename(external_xml)
            result = reader.case_reading(native,names,junit)
            self.assertIs(result['all_case_expectations_met'],exact)
            self.assertFalse(result['full_P8_accepted'])
            if not exact:self.assertIn('waveform_disagreement',result['cases'][3]['source_waveform_reading']['error'])


if __name__ == '__main__':
    unittest.main()
