"""Serialized store fixtures only; never simulated neuron observations."""
import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
import zlib

from Scripts.StructTrain.AxoneTimeLearner.durable_arbor_store_reading import (
    audit_window, digest, request_signature, sha, strict_json, unpack)


def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def image(channels=None):
    nodes = [dict(path='$', parameters={} if channels is None else dict(
        NumSomaMembraneParts=dict(binding=False,data=dict(type='signed_integer',value=str(channels)))))]
    if channels:
        nodes += [dict(path='$.Soma'+str(i+1), parameters={}) for i in range(channels)]
    model = dict(schema_version=1, nodes=nodes)
    return dict(valid=True, diagnostics=[], model=model, sha256=digest(model))


def payload(count=2, partial=False):
    tree, receiver = image(), image(2)
    revision = digest(dict(tree=tree['sha256'],receiver=receiver['sha256'],frequency_hz=1000))
    requests, envelopes = [], []
    for i in range(count):
        rid = 'r'+str(i+1)
        q = dict(receiver_id=rid,run_id='fixture/Characterization/'+rid,trial_id='window0',
                 sample_id='target',label='target',pattern_isi=[.002,.004],source_ticks=[2,6],
                 frequency_hz=1000,end_tick=12,soma_channels=2)
        requests.append(q)
        frames = [dict(time=t/1000,stimulus=int(t in (2,6)),lt_output=int(t == 9),
                       soma=[.1,.2],lt_potential=.01*t,
                       stimulus_history=[v/1000 for v in (2,6) if v <= t],
                       spike_history=[.009] if t >= 9 else []) for t in range(13)]
        native = dict(kind='native_recognition_trial',schema_version=3,
            **{k:q[k] for k in ('run_id','trial_id','sample_id','label','pattern_isi')},
            pattern_hash=digest(q['pattern_isi']),reset_policy='reset_per_trial',frequency_hz=1000,
            begin=0.,end=.012,closed_at=.012,maximum_samples=13,model_before=revision,model_after=revision,
            armed=True,complete=True,censored=False,valid=True,reason='window_closed',
            stimulus_onset=.002,stimulus_times=[.002,.006],spike_times=[.009],
            relative_stimulus_times=[0.,.004],relative_spike_times=[.007],spike_count=1,samples=frames,
            evaluation_verdict=None,soma_layout='full_physical_receiver',
            threshold_potential_source=dict(path='$.LTZone.Potential',**{'class':'NPulseLTZoneCommon'},
                sample_phase='native_after_children',units='model_units_SI_unverified'))
        if partial:
            native.update(samples=frames[:6],complete=False,valid=False,reason='incomplete',model_after='')
        event = dict(onset_tick=10,end_tick=11,peak=1.,right_censored=False)
        physical = dict(id=rid,model_before=receiver,model_after=receiver,
                        terminal_events=[[],[]],neuron_events=[] if partial else [event])
        envelopes.append(dict(kind='axone_arbor_receiver_observation',schema_version=1,
            receiver_id=rid,declared_receiver_id=rid,physical=physical,native=native))
    source_events = [dict(onset_tick=t,end_tick=t+1,peak=1.,right_censored=False) for t in (2,6)]
    joint = dict(kind='axone_arbor_joint_physical_observation',schema_version=1,
        capture_complete=not partial,physical_capture_complete=not partial,samples=6 if partial else 13,
        bindings=dict(receivers=[dict(id=q['receiver_id'],paths=[{},{}]) for q in requests]),
        stimulus=dict(frequency_hz=1000,end_tick=12,maximum_samples=13,source_isi_s=[.002,.004],
            expected_source_ticks=[2,6],trial_id='window0',run_id='fixture/Characterization',
            amplitude=1.,pulse_width_s=.001,begin_s=0.,end_s=.012),
        tree_before=tree,tree_after=tree,source_events=source_events[:1] if partial else source_events,
        reasons=['incomplete'] if partial else [],native_scalars=100,native_events=3)
    return requests, [joint]+envelopes


def write_store(root, requests, values, *, partial=False, member_edit=None):
    root.mkdir()
    header = encoded(dict(kind='axone_arbor_observation_store',schema_version=1,
        compression='qt_qcompress_zlib_v1',potential_units='arbitrary_model_units',
        maximum_json_bytes=128*1024**2,maximum_window_bytes=512*1024**2,
        maximum_store_bytes=32*1024**3,maximum_windows=1024,maximum_files=50000))
    (root/'store.json').write_bytes(header)
    declaration = encoded(dict(kind='axone_arbor_expected_window',schema_version=1,
        phase='Characterization',ordinal=0,receivers=[dict(receiver_id=q['receiver_id'],
            request=request_signature(q)) for q in requests]))
    declaration_name = 'declaration-'+sha(declaration)+'.json'
    (root/declaration_name).write_bytes(declaration)
    records, raws = [], []
    for i, value in enumerate(values):
        data = encoded(value)
        raw = len(data).to_bytes(4,'big')+zlib.compress(data)
        name = 'joint.json.z' if i == 0 else str(i-1)+'.receiver.json.z'
        records.append(dict(file=name,bytes=len(raw),sha256=sha(raw),json_bytes=len(data),json_sha256=sha(data),
                            role='joint' if i == 0 else 'receiver',
                            receiver_id='' if i == 0 else requests[i-1]['receiver_id']))
        raws.append(raw)
    if member_edit:
        member_edit(records)
    record = lambda name,raw:dict(file=name,bytes=len(raw),sha256=sha(raw))
    manifest = encoded(dict(kind='axone_arbor_observation_window',schema_version=1,
        compression='qt_qcompress_zlib_v1',phase='Characterization',ordinal=0,
        store_header=record('store.json',header),declaration=record(declaration_name,declaration),
        calibration_loadable=not partial,validation_error='',members=records))
    reference = sha(manifest)
    window = root/reference
    window.mkdir()
    (window/'manifest.json').write_bytes(manifest)
    for row,raw in zip(records,raws):
        # Malformed filenames are tested without writing outside the fixture.
        if '/' not in row['file'] and '\\' not in row['file']:
            (window/row['file']).write_bytes(raw)
    return reference


class DurableStoreReadingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name)
        self.addCleanup(self.temp.cleanup)

    def store(self, count=2, partial=False, mutate=None, member_edit=None):
        q, values = payload(count,partial)
        if mutate:
            mutate(values)
        root = self.base/('store'+str(len(list(self.base.iterdir()))))
        ref = write_store(root,q,values,partial=partial,member_edit=member_edit)
        return root,ref,q

    def audit(self, root, ref, q, **kwargs):
        return audit_window(root,ref,requests=q,phase='Characterization',ordinal=0,**kwargs)

    def test_reads_all_files_frames_and_composite_images(self):
        root,ref,q = self.store()
        before = {str(p.relative_to(root)):p.read_bytes() for p in root.rglob('*') if p.is_file()}
        out = self.audit(root,ref,q)
        self.assertEqual(out['physical']['full_native_frames_read'],26)
        self.assertTrue(out['physical']['physical_binding_complete'])
        self.assertFalse(out['physical']['physical_ownership_attested'])
        self.assertFalse(out['physical']['terminal_events_reconstructed_from_samples'])
        self.assertFalse(out['full_P8_accepted'])
        self.assertEqual(before,{str(p.relative_to(root)):p.read_bytes() for p in root.rglob('*') if p.is_file()})

    def test_one_and_sixteen_independent_recipients(self):
        for n in (1,16):
            root,ref,q = self.store(n)
            self.assertEqual(self.audit(root,ref,q)['physical']['full_native_frames_read'],13*n)

    def test_relocated_store_preserves_content_address(self):
        root,ref,q = self.store()
        moved = self.base/'relocated'
        shutil.copytree(root,moved)
        self.assertEqual(self.audit(root,ref,q),self.audit(moved,ref,q))

    def test_partial_capture_retained_without_calibration_admission(self):
        root,ref,q = self.store(partial=True)
        out = self.audit(root,ref,q)
        self.assertTrue(out['storage_file_audit_complete'])
        self.assertFalse(out['calibration_loadable'])
        self.assertFalse(out['physical']['physical_binding_complete'])
        self.assertEqual(out['physical']['full_native_frames_read'],0)

    def test_corrupt_compressed_member_rejected(self):
        root,ref,q = self.store()
        p = root/ref/'0.receiver.json.z'
        raw = bytearray(p.read_bytes());raw[-1] ^= 1;p.write_bytes(raw)
        with self.assertRaisesRegex(ValueError,'file_record'):
            self.audit(root,ref,q)

    def test_missing_member_rejected(self):
        root,ref,q = self.store()
        (root/ref/'0.receiver.json.z').unlink()
        with self.assertRaisesRegex(ValueError,'namespace'):
            self.audit(root,ref,q)

    def test_manifest_header_and_declaration_exact_bytes(self):
        for key in ('manifest.json','store.json','declaration'):
            root,ref,q = self.store()
            p = root/ref/key if key == 'manifest.json' else root/key
            if key == 'declaration':p = next(root.glob('declaration-*.json'))
            p.write_bytes(p.read_bytes()+b'\n')
            with self.assertRaises(ValueError):self.audit(root,ref,q)

    def test_extra_member_rejected(self):
        root,ref,q = self.store()
        (root/ref/'extra.tmp').write_bytes(b'x')
        with self.assertRaisesRegex(ValueError,'namespace'):self.audit(root,ref,q)

    def test_member_roles_cannot_be_swapped(self):
        root,ref,q = self.store(member_edit=lambda rows:rows[1].update(role='joint'))
        with self.assertRaisesRegex(ValueError,'roles'):self.audit(root,ref,q)

    def test_path_escape_rejected_before_member_read(self):
        root,ref,q = self.store(member_edit=lambda rows:rows[1].update(file='../outside.json.z'))
        with self.assertRaisesRegex(ValueError,'member_name'):self.audit(root,ref,q)

    def test_duplicate_receiver_or_member_rejected(self):
        root,ref,q = self.store(member_edit=lambda rows:rows[2].update(file=rows[1]['file']))
        with self.assertRaisesRegex(ValueError,'member_roster'):self.audit(root,ref,q)
        q[1]['receiver_id'] = q[0]['receiver_id']
        with self.assertRaisesRegex(ValueError,'duplicate_receiver'):self.audit(root,ref,q)

    def test_wrong_independently_declared_duration_label_or_packet(self):
        root,ref,q = self.store()
        for key,bad in (('end_tick',13),('label','foil'),('pattern_isi',[.002,.005])):
            changed = copy.deepcopy(q)
            for row in changed:row[key] = bad
            with self.assertRaises(ValueError):self.audit(root,ref,changed)

    def test_retained_tree_image_cannot_be_changed_with_native_hash_unchanged(self):
        def mutate(values):
            joint = values[0]
            joint['tree_before']['model']['nodes'][0]['parameters']['foreign'] = 1
            joint['tree_before']['sha256'] = digest(joint['tree_before']['model'])
        root,ref,q = self.store(mutate=mutate)
        with self.assertRaisesRegex(ValueError,'composite_revision_binding'):self.audit(root,ref,q)

    def test_physical_image_digest_cannot_be_forged(self):
        root,ref,q = self.store(mutate=lambda v:v[1]['physical']['model_before'].update(sha256='a'*64))
        with self.assertRaisesRegex(ValueError,'physical_image'):self.audit(root,ref,q)

    def test_physical_soma_count_bound_to_full_frame_roster(self):
        root,ref,q = self.store()
        for row in q:row['soma_channels'] = 4
        with self.assertRaisesRegex(ValueError,'typed_soma_count'):self.audit(root,ref,q)

    def test_interior_native_frame_cannot_hide_behind_fresh_storage_hashes(self):
        root,ref,q = self.store(mutate=lambda v:v[1]['native']['samples'][7].update(time=.0079))
        with self.assertRaisesRegex(ValueError,'sample_clock'):self.audit(root,ref,q)

    def test_native_and_physical_outputs_remain_separate(self):
        root,ref,q = self.store()
        row = self.audit(root,ref,q)['physical']['receivers']['r1']
        self.assertEqual(row['output_onset_ticks'],[9])
        self.assertEqual(row['physical_neuron_events'],1)

    def test_compressed_and_uncompressed_window_budgets(self):
        root,ref,q = self.store()
        for limits in (dict(maximum_window_bytes=1),dict(maximum_json_bytes=1),
                       dict(maximum_uncompressed_window_bytes=1)):
            with self.assertRaises(ValueError):self.audit(root,ref,q,**limits)

    def test_qcompress_truncation_and_trailing_stream_rejected(self):
        data = encoded(dict(x='test'))
        raw = len(data).to_bytes(4,'big')+zlib.compress(data)
        for bad in (raw[:-1],raw+b'x',raw+zlib.compress(b'other')):
            with self.assertRaises(ValueError):unpack(bad,len(data),sha(data),1000)

    def test_expansion_bomb_stops_at_declared_size(self):
        raw = (10).to_bytes(4,'big')+zlib.compress(b'x'*1000000)
        with self.assertRaisesRegex(ValueError,'expanded_beyond'):unpack(raw,10,'a'*64,1000)

    def test_compression_prefix_length_and_json_hash_rejected(self):
        data = encoded(dict(x=1));raw = len(data).to_bytes(4,'big')+zlib.compress(data)
        for size,signature in ((len(data)+1,sha(data)),(len(data),'a'*64)):
            with self.assertRaises(ValueError):unpack(raw,size,signature,1000)

    def test_duplicate_nonfinite_or_trailing_json_rejected(self):
        for raw in (b'{"a":1,"a":2}',b'{"a":NaN}',b'{"a":1e999}',b'{}{}',b'[]'):
            with self.assertRaises(ValueError):strict_json(raw)


if __name__ == '__main__':
    unittest.main()
