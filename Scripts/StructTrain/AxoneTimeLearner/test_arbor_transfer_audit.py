"""Data-only mutation tests; no generated trace is a neuronal-model result."""
from copy import deepcopy
import csv
import io
import math
import tempfile
from pathlib import Path
import unittest

import arbor_transfer_audit as audit
import arbor_transfer_runtime as runtime
from main_execution_budget import guarded_selection,validate_limits

def unit_trace():
    stream=io.StringIO(newline='');writer=csv.writer(stream,lineterminator='\n');writer.writerow(audit.COLUMNS)
    for tick in range(101):
        source=float(any(begin<=tick<begin+20 for begin in (1,25,50,75)))
        writer.writerow([tick,tick/20000,source,*([0.]*10)])
    return stream.getvalue().encode()

def changed(raw,tick,column,value):
    rows=list(csv.reader(io.StringIO(raw.decode())));rows[tick+1][column]=str(value)
    stream=io.StringIO(newline='');csv.writer(stream,lineterminator='\n').writerows(rows);return stream.getvalue().encode()

class ArborTransferAuditTests(unittest.TestCase):
    def test_reads_every_signal_in_three_unit_tables(self):
        result=audit.traces([unit_trace()]*3,[1,25,50,75],end_tick=100)
        self.assertEqual(len(result),3);self.assertEqual(sum(r['samples'] for r in result),303)
        self.assertEqual(result[0]['source_events'][0],{'onset_tick':1,'end_tick':21,'peak':1.,'right_censored':False})
    def test_identical_wrong_clock_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'clock'):audit.traces([changed(unit_trace(),0,1,.001)]*3,[1,25,50,75],end_tick=100)
    def test_identical_wrong_source_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'actual_source_packet'):audit.traces([changed(unit_trace(),1,2,0)]*3,[1,25,50,75],end_tick=100)
    def test_identical_missing_sample_is_rejected(self):
        raw=b'\n'.join(unit_trace().splitlines()[:-1])+b'\n'
        with self.assertRaisesRegex(ValueError,'missing_samples'):audit.traces([raw]*3,[1,25,50,75],end_tick=100)
    def test_identical_nonfinite_soma_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'nonfinite'):audit.traces([changed(unit_trace(),20,7,'nan')]*3,[1,25,50,75],end_tick=100)
    def test_one_ULP_joint_terminal_change_is_rejected(self):
        raw=unit_trace();other=changed(raw,20,3,math.nextafter(0.,math.inf))
        with self.assertRaisesRegex(ValueError,'waveform_difference'):audit.traces([raw,other,raw],[1,25,50,75],end_tick=100)
    def test_a_missing_entire_recording_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'three_recordings'):audit.traces([unit_trace()]*2,[1,25,50,75],end_tick=100)
    def test_duplicate_tick_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'row_inventory'):audit.trace(changed(unit_trace(),20,0,19),[1,25,50,75],end_tick=100)
    def test_source_pulse_width_is_checked(self):
        raw=unit_trace()
        for tick in range(2,21):raw=changed(raw,tick,2,0)
        with self.assertRaisesRegex(ValueError,'actual_source_packet'):audit.trace(raw,[1,25,50,75],end_tick=100)
    def test_true_flag_does_not_create_real_parent_bindings(self):
        source=Path(__file__).resolve().parents[3]
        c=runtime.h.read(source/(runtime.design.SOURCE+'span25_uniform_managed.json'))
        c.update(kind=runtime.KIND,runtime_execution_allowed=True)
        with self.assertRaisesRegex(RuntimeError,'real_runtime_bindings_required'):runtime.runtime_configuration(source,c)
    def test_one_missing_component_admission_fails_before_reading_any_archive(self):
        with self.assertRaisesRegex(RuntimeError,'two_component_admissions_required'):
            runtime.admissions(None,None,None,None,{'decoder':None},None)
    def test_runtime_projection_does_not_hide_changed_input(self):
        source=Path(__file__).resolve().parents[3];original=runtime.h.read(source/(runtime.design.SOURCE+'span25_uniform_managed.json'))
        c=deepcopy(original);c.update(kind=runtime.KIND,runtime_execution_allowed=True,training_binding={'unit_schema_only':True})
        self.assertEqual(runtime.source_projection(c),original)
        c['source_isi_s'][0]=math.nextafter(c['source_isi_s'][0],math.inf)
        self.assertNotEqual(runtime.source_projection(c),original)
    def test_one_case_selection_cannot_execute_another_condition(self):
        recipe={'kind':'axone_trained_arbor_transfer_contract','bound_condition_ids':['span25_uniform_managed']}
        c={'kind':runtime.KIND,'runtime_execution_allowed':True,'id':'span25_uniform_managed'}
        with self.assertRaises(ValueError):guarded_selection(recipe,c,runtime.TEST_PREFIX+'span50_uniform_managed')
        guarded_selection(recipe,c,runtime.TEST_PREFIX+'span25_uniform_managed')
    def test_three_window_resources_are_finite(self):
        value=runtime.limits();validate_limits(value)
        self.assertEqual((value['maximum_windows'],value['maximum_samples']),(3,90003))
    def test_external_file_roles_cannot_be_swapped_even_when_bytes_match(self):
        with tempfile.TemporaryDirectory(prefix='axone-arbor-input-unit-') as name:
            data=Path(name).resolve();self.assertTrue(data.is_relative_to(Path(tempfile.gettempdir()).resolve()))
            for entry in ('archive.root.json','native','analysis','archive','report','decoder','binding'):(data/entry).write_bytes(b'unit metadata only')
            c={'training_binding':{'native_pointer':{'archive_relative':'native'},'analysis_pointer':{'archive_relative':'analysis'},
                'archive':{'data_relative_path':'archive'},'training_report':{'data_relative_path':'report'}},
                'component_admissions':{'decoder':{'archive_relative':'decoder'},'binding':{'archive_relative':'binding'}}}
            c['external_data_inputs']=runtime.external_inputs(data,c);runtime.check_external_inputs(data,c)
            item=next(r for r in c['external_data_inputs'] if r['name']=='training_archive');item['path']=str(data/'report')
            with self.assertRaisesRegex(RuntimeError,'not_actual_dependencies'):runtime.check_external_inputs(data,c)
    def test_changed_external_checksum_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix='axone-arbor-input-unit-') as name:
            data=Path(name).resolve();self.assertTrue(data.is_relative_to(Path(tempfile.gettempdir()).resolve()))
            for entry in ('archive.root.json','native','analysis','archive','report','decoder','binding'):(data/entry).write_bytes(b'unit metadata only')
            c={'training_binding':{'native_pointer':{'archive_relative':'native'},'analysis_pointer':{'archive_relative':'analysis'},
                'archive':{'data_relative_path':'archive'},'training_report':{'data_relative_path':'report'}},
                'component_admissions':{'decoder':{'archive_relative':'decoder'},'binding':{'archive_relative':'binding'}}}
            c['external_data_inputs']=runtime.external_inputs(data,c);c['external_data_inputs'][0]['sha256']='0'*64
            with self.assertRaisesRegex(RuntimeError,'not_actual_dependencies'):runtime.check_external_inputs(data,c)

if __name__=='__main__':unittest.main()
