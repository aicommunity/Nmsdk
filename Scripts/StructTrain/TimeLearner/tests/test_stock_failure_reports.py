"""Actual stock failures: wave loss, selection integrity and readable reports."""
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
import unittest

from ..native_evidence import EvidenceError, load
from ..probe_diagnostics import read_partial_probe
from ..stock_failure_reports import select_failure_boundary


class StockFailureBoundaryTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        value = os.environ.get('TIMELEARNER_STOCK_THRESHOLD_STUDY')
        if not value:
            raise unittest.SkipTest('requires four real stock cold threshold controls')
        cls.source = Path(value)
        cls.native = {p.name: p/'native' for p in (cls.source/'runs').iterdir()}
        if len(cls.native) != 4:
            raise RuntimeError('requires all four actual stock threshold runs')
        cls.selected = {name: select_failure_boundary(p) for name, p in cls.native.items()}

    def subset(self, name):
        temporary = tempfile.TemporaryDirectory();self.addCleanup(temporary.cleanup)
        folder = Path(temporary.name)
        for filename in ['execution.json', 'train_stopped_summary.json']:
            shutil.copyfile(self.native[name]/filename, folder/filename)
        for row in self.selected[name]['probes']:
            for kind in ('packet', 'trace'):
                shutil.copyfile(self.native[name]/row[kind], folder/row[kind])
        return folder

    def test_all_actual_terminal_probes_preserve_invalid_training_role_and_input(self):
        for result in self.selected.values():
            self.assertEqual(result['training_outcome'], 'invalid_observation')
            self.assertIsNone(result['certificate'])
            self.assertEqual(result['probes'][-1]['role'], 'terminal-invalid')
            self.assertFalse(result['probes'][-1]['valid'])
            for row in result['probes']:
                self.assertEqual(row['input_id'], result['input_id'])
                self.assertEqual(row['input_index'], result['input_index'])
            if result['has_preceding_valid_same_input_probe']:
                self.assertEqual(len(result['probes']), 2)
                self.assertTrue(result['probes'][0]['valid'])

    def test_actual_high_threshold_missing_wave_has_complete_nonzero_membrane_response(self):
        for name in ('Classic-threshold-training100', 'Branch-threshold-training100'):
            selected = self.selected[name];row = selected['probes'][-1]
            self.assertTrue(row['complete'])
            self.assertEqual(row['stimulus_count'], 4)
            channel = selected['input_index'] if name.startswith('Classic') else 0
            assignment = next(a for a in row['burst_assignments'] if a['channel'] == channel)
            self.assertEqual(assignment['validity'], 'missing')
            self.assertEqual(len(assignment['waves']), 3)
            self.assertGreater(min(w['amplitude'] for w in assignment['waves']), 1e-6)
            self.assertFalse(row['audit']['valid_observation'])
            diagnostic = row['invalid_probe_diagnostics']
            self.assertTrue(diagnostic['trace_quality']['recorded_window_complete'])
            self.assertTrue(diagnostic['wave_arrays']['recorded_waves_checked'])
            self.assertFalse(diagnostic['wave_arrays']['valid_observation'])

    def test_absolute_time_window_roundoff_preserves_the_actual_late_branch_trace(self):
        name = 'Branch-threshold-training100';selected = self.selected[name]['probes'][-1]
        folder = self.native[name];packet = load(folder/selected['packet'])
        self.assertGreater(packet['observation']['specification']['begin'], 800)
        _, _, _, samples, _, quality = read_partial_probe(packet, folder/selected['trace'])
        self.assertEqual(len(samples), 3601)
        self.assertTrue(quality['recorded_window_complete'])

    def test_one_tick_window_change_is_not_accepted_as_floating_roundoff(self):
        name = 'Branch-threshold-training100';selected = self.selected[name]['probes'][-1]
        folder = self.native[name];packet = load(folder/selected['packet'])
        packet['requested_specification']['end'] += 1/2000
        with self.assertRaisesRegex(EvidenceError, 'partial_requested_window_mismatch'):
            read_partial_probe(packet, folder/selected['trace'])

    def test_changed_recorded_wave_does_not_survive_the_diagnostic_csv_crosscheck(self):
        name = 'Branch-threshold-training100';folder = self.subset(name)
        path = folder/self.selected[name]['probes'][-1]['packet']
        packet = load(path)
        packet['observation']['burst_assignments'][0]['waves'][0]['amplitude'] *= 2
        path.write_text(json.dumps(packet))
        with self.assertRaisesRegex(EvidenceError, 'diagnostic_trace_wave_value_mismatch'):
            select_failure_boundary(folder)

    def test_missing_predecessor_is_explicit_and_never_replaced_by_another_input(self):
        name = 'Classic-threshold-training100';folder = self.subset(name)
        previous = self.selected[name]['probes'][0]
        for kind in ('packet', 'trace'):
            (folder/previous[kind]).unlink()
        result = select_failure_boundary(folder)
        self.assertFalse(result['has_preceding_valid_same_input_probe'])
        self.assertEqual(len(result['probes']), 1)
        self.assertEqual(result['probes'][0]['role'], 'terminal-invalid')

    def test_duplicate_trial_id_is_rejected_before_selection(self):
        name = 'Classic-threshold-training100';folder = self.subset(name)
        path = folder/self.selected[name]['probes'][-1]['packet']
        packet = load(path)
        packet['observation']['specification']['trial_id'] = self.selected[name]['probes'][0]['trial_id']
        path.write_text(json.dumps(packet))
        with self.assertRaisesRegex(EvidenceError, 'duplicate_trial_id'):
            select_failure_boundary(folder)

    def test_reserved_capture_is_validated_and_not_selected_as_a_trial(self):
        from ..recording_policy import _signed
        folder = self.subset('Classic-threshold-training100')
        before = select_failure_boundary(folder)
        capture = _signed(dict(kind='nmsdk_probe_capture_digest', schema_version=1,
            encoding='trial-u64-time-stimulus-soma-binary64-le-v1', soma_channels=4,
            samples=1, trials=1, captured_before_text_export=True, sha256_samples='0'*64))
        path = folder/'train_stopped_trial_capture.json'
        path.write_text(json.dumps(capture), encoding='utf-8')
        self.assertEqual(select_failure_boundary(folder), before)
        capture['sha256'] = '0'*64
        path.write_text(json.dumps(capture), encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'capture_signature'):
            select_failure_boundary(folder)

    def test_real_failure_selection_and_wave_diagnostics_match_binary_trace(self):
        from ..recording_convert import convert, file_hash
        for name in self.selected:
            with self.subTest(name=name):
                folder = self.subset(name)
                before = select_failure_boundary(folder)
                for row in before['probes']:
                    trace = folder/row['trace']
                    target = folder/(trace.stem+'-conversion')
                    convert(trace, target, layout='native-probe-csv',
                            expected_sha256=file_hash(trace), packet_path=folder/row['packet'])
                    reference = dict(kind='nmsdk_trace_reference', schema_version=1,
                        container=target.name+'/recording.nmrec', stream=1,
                        packet_trial_id=row['trial_id'])
                    trace.with_suffix('.nmtrace').write_text(json.dumps(reference), encoding='utf-8')
                    trace.unlink()
                after = select_failure_boundary(folder)
                for result in (before, after):
                    for row in result['probes']:
                        row.pop('trace_sha256')
                        row['trace'] = Path(row['trace']).stem
                self.assertEqual(after, before)

    def test_real_failure_selection_reads_packed_packets_and_trace_references(self):
        import io
        from ..recording_policy import _signed, wrap_job
        from ..trace_io import TraceSessionWriter, probe_rows
        for name in self.selected:
            with self.subTest(name=name):
                folder = self.subset(name)
                before = select_failure_boundary(folder)
                packed = folder/'packed';packed.mkdir()
                # Runtime keeps the aggregate summary as a physical control
                # artifact; the historical Branch summary is over64MiB.
                shutil.copyfile(folder/'train_stopped_summary.json', packed/'train_stopped_summary.json')
                members = []
                with (packed/'recording.nmrec').open('xb') as data:
                    writer = TraceSessionWriter(data, dict(source='actual_stock_failure_test'))
                    values = {}
                    for row in before['probes']:
                        packet = load(folder/row['packet'])
                        samples = iter(probe_rows(folder/row['trace'], packet));columns = next(samples)
                        stream = writer.register_stream([dict(name=n, units='model_units_SI_unverified',
                            source='declared_legacy:'+n) for n in columns[1:]])
                        writer.begin_trial(stream, dict(trial_id=row['trial_id']))
                        for sample in samples:
                            writer.append_sample(stream, float(sample[0]), [float(v) for v in sample[1:]])
                        writer.end_observation(stream, complete=row['complete'], valid=row['valid'],
                            reason=packet['native_status'], packet=packet)
                        values[row['packet']] = packet
                        values[Path(row['trace']).with_suffix('.nmtrace').name] = dict(
                            kind='nmsdk_trace_reference', schema_version=1, container='recording.nmrec',
                            stream=stream, packet_trial_id=row['trial_id'])
                    for path, value in values.items():
                        raw = json.dumps(value).encode('utf-8')
                        ref = writer.append_member(path, io.BytesIO(raw), len(raw), hashlib.sha256(raw).hexdigest())
                        members.append({k:ref[k] for k in ('path','bytes','sha256')})
                    writer.end_run(dict(execution='converted'))
                job = _signed(dict(kind='timelearner_native_probe_job', schema_version=1))
                (packed/'recording-envelope.json').write_text(json.dumps(wrap_job(job)), encoding='utf-8')
                records = [dict(path=p.name, bytes=p.stat().st_size,
                    sha256=hashlib.sha256(p.read_bytes()).hexdigest()) for p in packed.iterdir()]
                execution = load(folder/'execution.json');execution.pop('sha256', None)
                execution['artifacts'] = records+members
                (packed/'execution.json').write_text(json.dumps(_signed(execution)), encoding='utf-8')
                after = select_failure_boundary(packed)
                for result in (before, after):
                    for row in result['probes']:
                        row.pop('trace_sha256');row.pop('packet_sha256')
                        row['trace'] = Path(row['trace']).stem
                self.assertEqual(after, before)
                self.assertFalse(any(p.suffix in ('.csv','.nmtrace') for p in packed.iterdir()))

    def test_corrupt_primary_timestamp_is_rejected(self):
        name = 'Branch-threshold-training100';folder = self.subset(name)
        trace = folder/self.selected[name]['probes'][-1]['trace']
        with trace.open(newline='') as stream:
            rows = list(csv.reader(stream))
        rows[1][0] = 'not-a-time'
        with trace.open('w', newline='') as stream:
            csv.writer(stream).writerows(rows)
        with self.assertRaises(EvidenceError):
            select_failure_boundary(folder)

    def test_terminal_claimed_valid_cannot_be_reported_as_a_failure(self):
        name = 'Branch-threshold-training100';folder = self.subset(name)
        path = folder/self.selected[name]['probes'][-1]['packet']
        packet = load(path);packet['observation']['valid'] = True
        path.write_text(json.dumps(packet))
        with self.assertRaisesRegex(EvidenceError, 'last_probe_is_not_invalid'):
            select_failure_boundary(folder)


class StockFailureReportTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        value = os.environ.get('TIMELEARNER_STOCK_FAILURE_REPORT')
        if not value:
            raise unittest.SkipTest('requires completed production failure-boundary report')
        cls.root = Path(value);cls.manifest = load(cls.root/'manifest.json')

    def test_four_conditions_keep_explicit_diagnostic_role(self):
        m = self.manifest
        self.assertEqual(m['kind'], 'stock_training_failure_temporal_report')
        self.assertEqual(len(m['reports']), 4)
        self.assertEqual({(r['topology'], r['initial_threshold']) for r in m['reports']},
                         {(t, v) for t in ('Classic', 'Branch') for v in (.0117, 100.)})
        for flag in ('native_rerun', 'training_completed', 'calibration_performed', 'visual_acceptance_complete'):
            self.assertFalse(m[flag])
        self.assertIsNone(m['scientific_verdict'])
        self.assertGreater(m['trial_soma_pairs'], 0)

    def test_primary_copies_all_somas_and_common_numeric_axes(self):
        for row in self.manifest['reports']:
            name = row['name'];folder = self.root/name
            index = load(folder/'manifest.json');limits = None
            self.assertEqual(len(index['reports']), len(row['selection']['probes']))
            for entry, selected in zip(index['reports'], row['selection']['probes']):
                report = folder/entry['folder'];m = load(report/'manifest.json')
                packet = self.root/'primary'/name/selected['packet']
                trace = self.root/'primary'/name/selected['trace']
                self.assertEqual((report/'primary/probe.json').read_bytes(), packet.read_bytes())
                self.assertEqual((report/'primary/trace.csv').read_bytes(), trace.read_bytes())
                self.assertEqual(m['primary_audit']['valid_observation'], selected['valid'])
                self.assertEqual(len(m['figures']), 4 if row['topology'] == 'Classic' else 1)
                actual = [f['views'][0]['y_limits'] for f in m['figures']]
                if limits is None:
                    limits = actual
                self.assertEqual(actual, limits)

    def test_every_native_zoom_is_readable_and_cache_hashes_match(self):
        from PIL import Image
        pairs = 0
        for row in self.manifest['reports']:
            folder = self.root/row['name']
            for entry in load(folder/'manifest.json')['reports']:
                report = folder/entry['folder']
                for figure in load(report/'manifest.json')['figures']:
                    pairs += 1;views = figure['views']
                    self.assertTrue(any(v['time_view'] == 'overview' for v in views))
                    self.assertTrue(any(v['time_view'] != 'overview' for v in views))
                    for view in views:
                        self.assertFalse(view['downsampling'])
                        if view['time_view'] != 'overview':
                            self.assertGreaterEqual(view['minimum_native_tick_pixels_on_zoom'], 8)
                        png, svg, pdf = [report/p for p in view['files']]
                        with Image.open(png) as image:
                            self.assertEqual(image.size, (1920, 960))
                        self.assertIn('Actual shared input', svg.read_text())
                        self.assertTrue(pdf.read_bytes().startswith(b'%PDF-'))
        self.assertEqual(pairs, self.manifest['trial_soma_pairs'])
        for name, digest in load(self.root/'SHA256SUMS.json').items():
            self.assertEqual(hashlib.sha256((self.root/name).read_bytes()).hexdigest(), digest)

    def test_small_real_branch_rebound_has_a_sample_marked_readable_local_view(self):
        row = next(r for r in self.manifest['reports'] if r['name'] == 'Branch-threshold-low')
        selected = row['selection']['probes'][-1]
        wave = selected['burst_assignments'][0]['waves'][2]
        self.assertLess(wave['amplitude'], 2e-5)
        self.assertGreater(wave['amplitude'], 1e-6)
        folder = self.root/row['name']
        entry = load(folder/'manifest.json')['reports'][-1]
        figure = load(folder/entry['folder']/'manifest.json')['figures'][0]
        from ..native_evidence import equal
        view = next(v for v in figure['views'] if 'peak_detail' in v and
                    equal(v['peak_detail']['peak_sample_time'], wave['time']))
        self.assertEqual(view['time_view'], 'measured_peak_detail')
        self.assertEqual(view['y_scale'], 'local_detail')
        self.assertTrue(view['sample_markers'])
        indices = view['peak_detail']
        self.assertLessEqual(indices['last_sample_index']-indices['first_sample_index'], 20)
        trace = self.root/'primary'/row['name']/selected['trace']
        with trace.open(newline='') as stream:
            samples = list(csv.reader(stream))[1:]
        values = [float(s[2]) for s in samples[indices['first_sample_index']:indices['last_sample_index']+1]]
        self.assertGreater((max(values)-min(values))/(view['y_limits'][1]-view['y_limits'][0]), .5)
