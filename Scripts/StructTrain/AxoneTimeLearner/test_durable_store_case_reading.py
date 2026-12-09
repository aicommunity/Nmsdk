"""Whole-case serialized evidence fixtures; old test suites are never run."""
import copy
from pathlib import Path
import shutil
import struct
import tempfile
import unittest
import zlib

from Scripts.StructTrain.AxoneTimeLearner.durable_store_case_reading import (
    EXPECTED, REOPEN, PARTIAL, audit_cases, cold_copies, files, load, primary, read_partial,
    read_reopen, requests, threshold_images)
from Scripts.StructTrain.AxoneTimeLearner.native23_calibration_reading import native_design
from Scripts.StructTrain.AxoneTimeLearner.test_durable_arbor_store_reading import encoded, image
from Scripts.StructTrain.AxoneTimeLearner.test_native23_calibration_reading import files as cal_fixture
from Scripts.StructTrain.AxoneTimeLearner.test_native_threshold_proposal_reading import golden
from Scripts.StructTrain.AxoneTimeLearner.durable_arbor_store_reading import (
    digest, request_signature, sha)


HEADER = dict(kind='axone_arbor_observation_store',schema_version=1,
    compression='qt_qcompress_zlib_v1',potential_units='arbitrary_model_units',
    maximum_json_bytes=128*1024**2,maximum_window_bytes=512*1024**2,
    maximum_store_bytes=32*1024**3,maximum_windows=1024,maximum_files=50000)


def receiver(threshold=1., gain=2.):
    out = image(2)
    binary = lambda v:dict(binding=False,data=dict(type='binary64',value=struct.pack('>d',v).hex()))
    out['model']['nodes'][0]['parameters']['FeedbackGain'] = binary(gain)
    out['model']['nodes'].append(dict(path='$.LTZone',parameters=dict(Threshold=binary(threshold))))
    out['sha256'] = digest(out['model'])
    return out


def emit_window(root, q, values, phase, ordinal, partial=False):
    record = lambda name,raw:dict(file=name,bytes=len(raw),sha256=sha(raw))
    declaration = encoded(dict(kind='axone_arbor_expected_window',schema_version=1,phase=phase,ordinal=ordinal,
        receivers=[dict(receiver_id=r['receiver_id'],request=request_signature(r)) for r in q]))
    declaration_name = 'declaration-'+sha(declaration)+'.json'
    (root/declaration_name).write_bytes(declaration)
    rows, compressed = [], []
    for i, value in enumerate(values):
        raw = encoded(value)
        packed = len(raw).to_bytes(4,'big')+zlib.compress(raw)
        name = 'joint.json.z' if i == 0 else str(i-1)+'.receiver.json.z'
        rows.append(dict(**record(name,packed),json_bytes=len(raw),json_sha256=sha(raw),
                         role='joint' if i == 0 else 'receiver',receiver_id='' if i == 0 else q[i-1]['receiver_id']))
        compressed.append(packed)
    manifest = encoded(dict(kind='axone_arbor_observation_window',schema_version=1,phase=phase,ordinal=ordinal,
        compression='qt_qcompress_zlib_v1',store_header=record('store.json',(root/'store.json').read_bytes()),
        declaration=record(declaration_name,declaration),calibration_loadable=not partial,validation_error='',members=rows))
    ref = sha(manifest)
    window = root/ref;window.mkdir()
    (window/'manifest.json').write_bytes(manifest)
    for row,raw in zip(rows,compressed):(window/row['file']).write_bytes(raw)
    return ref,dict(phase=phase,ordinal=ordinal,declaration=record(declaration_name,declaration),
                    store_attempted=True,window_reference=ref)


def report(root, declarations):
    inventory = files(root)
    return dict(**{k:HEADER[k] for k in ('kind','schema_version','compression')},root=str(root),faulted=False,
        stored_windows=len(declarations),written_files=len(inventory),written_bytes=sum(r['bytes'] for r in inventory.values()),
        declarations=declarations,in_memory_observation_history_retained=False,
        full_window_members_audited_on_each_primary_load=False,classification_evaluated=False,full_P8_accepted=False)


def primary_fixture(root):
    root.mkdir();(root/'store.json').write_bytes(encoded(HEADER))
    data = cal_fixture(2)
    summary = data['joint-calibration-summary.json']
    design = native_design(2,soma_channels=2)
    tree, soma = image(),receiver()
    revision = digest(dict(tree=tree['sha256'],receiver=soma['sha256'],frequency_hz=2000))
    declarations, all_native = [], []
    for ordinal in range(2):
        q = requests(design,'Characterization',ordinal)
        native = data['joint-cal-Characterization_'+str(ordinal)+'.json']
        envelopes = []
        for i, value in enumerate(native):
            value['model_before'] = value['model_after'] = revision
            for frame in value['samples']:frame['soma'] = frame['soma'][:2]
            physical = dict(id=q[i]['receiver_id'],model_before=soma,model_after=soma,
                            terminal_events=[[],[]],neuron_events=[])
            envelopes.append(dict(kind='axone_arbor_receiver_observation',schema_version=1,
                receiver_id=q[i]['receiver_id'],declared_receiver_id=q[i]['receiver_id'],physical=physical,native=value))
        trial = design['trials'][ordinal]
        joint = dict(kind='axone_arbor_joint_physical_observation',schema_version=1,
            capture_complete=True,physical_capture_complete=True,samples=601,
            bindings=dict(receivers=[dict(id=q['receiver_id'],paths=[{},{}]) for q in q]),
            stimulus=dict(frequency_hz=2000,end_tick=600,maximum_samples=601,
                source_isi_s=trial['pattern_isi'],expected_source_ticks=trial['source_ticks'],
                run_id=design['run_id']+'/Characterization',trial_id='window'+str(ordinal),
                amplitude=1.,pulse_width_s=.001,begin_s=native[0]['begin'],end_s=native[0]['end']),
            tree_before=tree,tree_after=tree,source_events=[dict(onset_tick=t,end_tick=t+2,
                peak=1.,right_censored=False) for t in trial['source_ticks']],reasons=[],native_scalars=100,native_events=3)
        ref, declared = emit_window(root,q,[joint]+envelopes,'Characterization',ordinal)
        declarations.append(declared);all_native.append(native)
        summary['journal'][ordinal].update(window_reference=ref,observation_sha256=[digest(v) for v in native])
    for i,row in enumerate(summary['recipients']):
        observations = [w[i] for w in all_native]
        evidence = golden(observations,dict(training_pattern_hash=digest([.01,.08]),minimum_threshold=1e-9,
                          maximum_threshold=1.),target=.4,foil=.6,early=.1,threshold=None,status='no_measured_gap')
        evidence['model_revision'] = revision
        evidence['sha256'] = digest({k:v for k,v in evidence.items() if k != 'sha256'})
        row['proposal'] = evidence
    return summary,report(root,declarations),declarations[0]['window_reference']


def reopen_fixture(folder):
    folder.mkdir()
    root = folder/'primary-store'
    summary,store,ref = primary_fixture(root)
    (folder/'joint-calibration-summary.json').write_bytes(encoded(summary))
    (folder/'durable-store-summary.json').write_bytes(encoded(store))
    (folder/'store-fixture.json').write_bytes(encoded(dict(kind='axone_arbor_store_engineering_fixture',
        source_M=2,frequency_hz=2000,full_P8_accepted=False)))
    declaration = load(root/ref/'manifest.json')['declaration']['file']
    for suffix in ('relocated-cold-copy','corrupt-cold-copy','missing-cold-copy','changed-manifest-copy',
                   'changed-header-copy','foreign-member-copy'):
        clone = folder/suffix;clone.mkdir()
        for name in ('store.json',declaration):shutil.copyfile(root/name,clone/name)
        shutil.copytree(root/ref,clone/ref)
    path = folder/'corrupt-cold-copy'/ref/'0.receiver.json.z'
    raw = bytearray(path.read_bytes());raw[-1] ^= 1;path.write_bytes(raw)
    path = folder/'missing-cold-copy'/ref/'0.receiver.json.z'
    path.rename(path.with_name(path.name+'.deliberately-absent'))
    for path in (folder/'changed-manifest-copy'/ref/'manifest.json',folder/'changed-header-copy'/'store.json'):
        path.write_bytes(path.read_bytes()+b'\n')
    (folder/'foreign-member-copy'/ref/'undeclared.tmp').write_bytes(b'x')
    for name in ('budget-refusal-store','inconsistent-common-packet-store'):
        path = folder/name;path.mkdir();header = dict(HEADER)
        if name == 'budget-refusal-store':header['maximum_files'] = 1
        (path/'store.json').write_bytes(encoded(header))
    return root,ref


def partial_fixture(folder):
    folder.mkdir()
    root = folder/'partial-store';root.mkdir();(root/'store.json').write_bytes(encoded(HEADER))
    # One declared M2 window, only the first six captured frames retained.
    temporary = folder/'temporary'
    summary,_,ref = primary_fixture(temporary)
    from Scripts.StructTrain.AxoneTimeLearner.durable_store_case_reading import values
    packet = values(temporary,ref)
    packet = packet[:2]
    packet[0].update(capture_complete=False,physical_capture_complete=False,samples=6,reasons=['incomplete'],
                     source_events=[])
    packet[0]['bindings']['receivers'] = packet[0]['bindings']['receivers'][:1]
    packet[1]['native'].update(complete=False,valid=False,reason='incomplete',model_after='')
    packet[1]['native']['samples'] = packet[1]['native']['samples'][:6]
    q = requests(native_design(1,soma_channels=2),'Characterization',0)
    _,declared = emit_window(root,q,packet,'Characterization',0,partial=True)
    (folder/'partial-store-summary.json').write_bytes(encoded(report(root,[declared])))
    (folder/'store-fixture.json').write_bytes(encoded(dict(kind='axone_arbor_store_engineering_fixture',
        source_M=2,frequency_hz=2000,full_P8_accepted=False)))
    # Only this newly created fixture tree is removed, never a production path.
    assert temporary.resolve().parent == folder.resolve() and temporary.name == 'temporary'
    assert not temporary.is_symlink() and not temporary.is_junction()
    shutil.rmtree(temporary)


class DurableStoreCaseTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def test_reads_real_size_negative_calibration_and_all_six_cold_copy_outcomes(self):
        folder = self.base/'reopen';reopen_fixture(folder)
        result = read_reopen(folder)
        self.assertEqual(result['full_native_frames_read'],2404)
        self.assertEqual(len(result['cold_copies']),6)
        self.assertTrue(all(v['complete'] for v in result['cold_copies'].values()))
        self.assertTrue(result['calibration']['characterization_proposals_recomputed'])
        self.assertTrue(all(r['reported_state']=='NoMeasuredGap' for r in result['calibration']['recipient_decisions'].values()))
        self.assertFalse(result['full_P8_accepted'])

    def test_partial_six_frames_retained_without_complete_cal_or_binding(self):
        folder = self.base/'partial';partial_fixture(folder)
        out = read_partial(folder)
        self.assertEqual(out['partial_samples_retained'],6)
        self.assertFalse(out['calibration_loadable'])
        self.assertFalse(out['physical_binding_complete'])

    def test_journal_digest_mutation_rejected(self):
        root = self.base/'primary';summary,report,_ = primary_fixture(root)
        summary['journal'][0]['observation_sha256'][0] = 'a'*64
        with self.assertRaisesRegex(ValueError,'series_observation_digest'):primary(root,summary,report)

    def test_resigned_proposal_cannot_replace_full_frame_reconstruction(self):
        root = self.base/'primary';summary,report,_ = primary_fixture(root)
        proposal = summary['recipients'][0]['proposal'];proposal['foil_maximum_full'] = .7
        proposal['sha256'] = digest({k:v for k,v in proposal.items() if k != 'sha256'})
        with self.assertRaisesRegex(ValueError,'disagrees_with_full_measured_frames'):primary(root,summary,report)

    def test_extra_primary_file_or_wrong_store_accounting_rejected(self):
        root = self.base/'primary';summary,report,_ = primary_fixture(root)
        report['written_bytes'] += 1
        with self.assertRaisesRegex(ValueError,'file_accounting'):primary(root,summary,report)
        report['written_bytes'] -= 1;(root/'foreign.tmp').write_bytes(b'x')
        with self.assertRaisesRegex(ValueError,'root_namespace'):primary(root,summary,report)

    def test_second_changed_byte_in_corrupt_copy_cannot_hide_behind_expected_failure(self):
        folder = self.base/'reopen';root,ref = reopen_fixture(folder)
        path = folder/'corrupt-cold-copy'/ref/'0.receiver.json.z'
        raw = bytearray(path.read_bytes());raw[-2] ^= 1;path.write_bytes(raw)
        with self.assertRaisesRegex(ValueError,'corruption_not_exact'):cold_copies(folder,root,ref)

    def test_absence_of_declared_corruption_rejected(self):
        folder = self.base/'reopen';root,ref = reopen_fixture(folder)
        shutil.copyfile(root/ref/'0.receiver.json.z',folder/'corrupt-cold-copy'/ref/'0.receiver.json.z')
        with self.assertRaisesRegex(ValueError,'corruption_not_exact'):cold_copies(folder,root,ref)

    def test_extra_clone_change_rejected_even_when_expected_corrupt_member_exists(self):
        folder = self.base/'reopen';root,ref = reopen_fixture(folder)
        (folder/'corrupt-cold-copy'/'extra.tmp').write_bytes(b'x')
        with self.assertRaisesRegex(ValueError,'changed_more_than_declared'):cold_copies(folder,root,ref)

    def test_window_alias_and_wrong_purpose_rejected(self):
        root = self.base/'primary';summary,report,_ = primary_fixture(root)
        summary['journal'][1]['window_reference'] = summary['journal'][0]['window_reference']
        with self.assertRaisesRegex(ValueError,'unique_window_reference'):primary(root,summary,report)

    def test_actual_threshold_only_edit_bound_to_persisted_window_images(self):
        before,after = receiver(),receiver(.5)
        summary = dict(recipients=[dict(receiver_id='r1',state='Confirmed',initial_threshold=1.,
            current_threshold=.5,proposal=dict(threshold=.5))],threshold_edits=[dict(receiver_id='r1',
                before=before,after=after,only_parameter='LTZone.Threshold',initial_threshold=1.,proposed_threshold=.5)])
        packet = lambda v:[{},dict(physical=dict(model_before=v))]
        windows = [packet(v) for v in (before,before,after,after,after,after)]
        self.assertTrue(threshold_images(summary,windows)['complete'])
        windows[-1] = packet(before)
        with self.assertRaisesRegex(ValueError,'images_not_bound'):threshold_images(summary,windows)

    def test_all_five_cases_accounted_and_cpp_failure_preserved(self):
        native = self.base/'native';native.mkdir();probe = native/'AxoneNativeProbe';probe.mkdir()
        reopen_fixture(probe/REOPEN.split('.')[1]);partial_fixture(probe/PARTIAL.split('.')[1])
        junit = dict(rows={name:[dict(passed=True)] for name in EXPECTED},parse_error=None,
                     missing=[],unexpected=[],duplicates=[])
        result = audit_cases(native,list(files(native)),junit)
        self.assertTrue(result['all_case_expectations_met'])
        self.assertEqual(result['declared_cases'],5)
        junit['rows'][REOPEN][0]['passed'] = False
        result = audit_cases(native,list(files(native)),junit)
        self.assertTrue(result['available_evidence_reading_complete'])
        self.assertFalse(result['all_case_expectations_met'])
        self.assertFalse(result['cases'][3]['native_assertion_passed'])

    def test_unassigned_artifact_prevents_whole_acceptance(self):
        native = self.base/'native';native.mkdir();(native/'foreign.json').write_bytes(b'{}')
        junit = dict(rows={},parse_error=None,missing=list(EXPECTED),unexpected=[],duplicates=[])
        result = audit_cases(native,list(files(native)),junit)
        self.assertEqual(result['unassigned_artifacts'],['foreign.json'])
        self.assertFalse(result['all_case_expectations_met'])


if __name__ == '__main__':
    unittest.main()
