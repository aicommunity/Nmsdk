"""Fault fixtures are synthetic parser inputs, never neural execution evidence."""
import copy
import csv
import io
import json
import struct
import unittest
import feedback_first_reference_reading as r


def parameter(value):
    return dict(binding=False,data=dict(type='binary64',value=struct.pack('>d',value).hex()),mask='257')


def fixture(gain=0.,tag='Synthetic'):
    prefix='AxoneManaged_'+tag+'_'
    nodes=[dict(path='$',frequency_hz='2000',parameters={'UncontrolledLeak':parameter(1.)},child_order=list(r.MEMBRANES),**{'class':prefix+'Neuron'})]
    for name in r.MEMBRANES:
        nodes.append(dict(path='$.'+name,frequency_hz='2000',parameters=dict(FeedbackGain=parameter(gain),
            NumExcitatorySynapses=dict(binding=False,data=dict(type='signed_integer',value='1'))),**{'class':prefix+'Body_Membrane'}))
        for channel in ('ExcChannel','InhChannel'):
            nodes.append(dict(path='$.'+name+'.'+channel,frequency_hz='2000',parameters={'Capacity':parameter(1e-9)},**{'class':prefix+channel}))
    for name in ('Dendrite1_1','Dendrite2_1'):
        nodes.append(dict(path='$.'+name+'.ExcSynapse1',frequency_hz='2000',parameters={'Resistance':parameter(86e6)},**{'class':prefix+'Synapse'}))
    nodes.append(dict(path='$.LTZone',frequency_hz='2000',parameters={'Threshold':parameter(.0035)},**{'class':prefix+'LTZone'}))
    identity=dict(kind='semantic_model_identity',schema_version=2,valid=True,canonical_encoding='length-framed-utf8-binary64-v1',
        model=dict(schema_version=2,nodes=nodes,bindings=[],caches=[],stimulus_ports=[]))
    profile=dict(generator_class='NPulseGeneratorTransit',amplitude=1,pulse_length=.001,frequency_hz=2000,
        frequency_deviation=0,use_transit_signal=False,use_pattern_output=False)
    spec=dict(schema_version=3,wave_assignment='ordered_whole_burst',peak_selection='assigned_burst_wave',begin=0,end=.3,
        maximum_samples=601,maximum_sample_gap=.0005,expected_stimulus_ids=['pulse0','pulse1'],stimulus_profile=profile)
    wave=dict(time=.0215,raw_potential=.004,stimulus_id='',amplitude=.004)
    obs=dict(complete=True,valid=False,sample_count=601,specification=spec,reasons=['burst_missing:0','burst_missing:1'],
        peaks=[dict(input_id=name,stimulus_id=pulse,validity='missing',time=None,raw_potential=None) for name,pulse in (('axon_first','pulse0'),('axon_last','pulse1'))],
        burst_assignments=[dict(channel=c,validity='missing',waves=[copy.deepcopy(wave)]) for c in (0,1)])
    probe=dict(capture_complete=True,packet_preserved=True,receiver_model_identity=identity,
        evidence=dict(kind='timelearner_native_probe_evidence',evidence_schema_version=2,
            prepared=dict(routing='axone_full_burst',input_id='axon_first'),observation=obs))
    report=dict(kind='axone_managed_training_attempt',requested_presentations=1,actual_presentations=1,training_complete=False,
        classification_evaluated=False,journal=[])
    feasibility=dict(kind='axone_feedback_first_reference_feasibility',schema_version=1,potential_units='arbitrary_model_units',
        feedback_gain=gain,receiver_threshold=.0035,frequency_hz=2000,end_tick=600,source_M=2,source_isi_s=[.01,.08],
        only_first_reference_requested=True,capture_complete=True,packet_preserved=True,wave_assignment_valid=False,
        ordered_whole_burst_criterion_changed=False,full_training_executed=False,classification_evaluated=False,
        full_P8_accepted=False,actual_bank_write_required_in_this_probe=False,managed_report=report,
        actual_membrane_readbacks=[dict(path=n,feedback_gain=gain) for n in r.MEMBRANES])
    stream=io.StringIO(newline='');writer=csv.writer(stream,lineterminator='\n');writer.writerow(r.COLUMNS)
    for i in range(601):
        soma=.004 if i==43 else (-.1 if i==100 else 0.)
        writer.writerow((i,i/2000.,int(i in (20,21,180,181)),int(i in (32,33,192,193)),int(i in (32,33,192,193)),
            soma,soma,soma,int(i==42)))
    return dict(gain=gain,feasibility=feasibility,probe=probe,csv=stream.getvalue().encode())


def read(case):return r.read_case(case['gain'],case['feasibility'],case['probe'],case['csv'])


def edit_cell(case,row,column,value):
    rows=list(csv.reader(io.StringIO(case['csv'].decode())));rows[row+1][column]=str(value)
    stream=io.StringIO(newline='');writer=csv.writer(stream,lineterminator='\n');writer.writerows(rows);case['csv']=stream.getvalue().encode()


class Reading(unittest.TestCase):
    def test_exact_grid_remains_numeric_and_never_certifies_execution(self):
        cases=[dict(test_id='Synthetic.'+str(i),**fixture(g,'Gain'+str(i))) for i,g in enumerate(r.GAINS)]
        value=r.read_grid([c['test_id'] for c in cases],cases)
        self.assertEqual(value['samples_read'],4207);self.assertFalse(value['execution_attested']);self.assertFalse(value['profile_selected_automatically'])
    def test_missing_reordered_or_duplicate_conditions_are_refused(self):
        cases=[dict(test_id='Synthetic.'+str(i),**fixture(g)) for i,g in enumerate(r.GAINS)];ids=[c['test_id'] for c in cases]
        for values in (cases[:-1],list(reversed(cases)),cases[:-1]+[cases[0]]):
            with self.subTest(count=len(values)),self.assertRaises(ValueError):r.read_grid(ids,values)
    def test_negative_native_wave_assignment_is_not_replaced_by_a_numeric_maximum(self):
        value=read(fixture());self.assertFalse(value['native_observation_valid'])
        self.assertEqual(value['potentials'][0]['maximum'],.004);self.assertEqual(value['potentials'][0]['minimum'],-.1)
        self.assertEqual(value['native_peaks'][0]['validity'],'missing')
    def test_missing_source_pulse_is_refused(self):
        c=fixture();edit_cell(c,180,2,0);edit_cell(c,181,2,0)
        with self.assertRaises(ValueError):read(c)
    def test_changed_terminal_delay_is_refused(self):
        c=fixture();edit_cell(c,32,3,0)
        with self.assertRaises(ValueError):read(c)
    def test_incomplete_window_is_refused(self):
        c=fixture();c['csv']=b'\n'.join(c['csv'].splitlines()[:-1])+b'\n'
        with self.assertRaises(ValueError):read(c)
    def test_extra_columns_are_refused(self):
        c=fixture();c['csv']=c['csv'].replace(b'0,0.0,',b'0,0.0,1,',1)
        with self.assertRaises(ValueError):read(c)
    def test_duplicate_header_is_refused(self):
        c=fixture();c['csv']+=(','.join(r.COLUMNS)+'\n').encode()
        with self.assertRaises(ValueError):read(c)
    def test_nonfinite_trace_is_refused(self):
        for v in ('nan','inf','-inf'):
            c=fixture();edit_cell(c,44,5,v)
            with self.subTest(v=v),self.assertRaises(ValueError):read(c)
    def test_repeated_tick_and_wrong_sample_clock_are_refused(self):
        for col,v in ((0,42),(1,.99)):
            c=fixture();edit_cell(c,43,col,v)
            with self.subTest(col=col),self.assertRaises(ValueError):read(c)
    def test_declared_gain_does_not_replace_actual_canonical_parameter_readback(self):
        c=fixture();c['probe']['receiver_model_identity']['model']['nodes'][1]['parameters']['FeedbackGain']=parameter(.5)
        with self.assertRaises(ValueError):read(c)
    def test_wrong_capacity_and_resistance_are_refused(self):
        for suffix,key,value in (('Dendrite1_1.ExcChannel','Capacity',2e-9),('Dendrite1_1.ExcSynapse1','Resistance',87e6)):
            c=fixture();node=next(n for n in c['probe']['receiver_model_identity']['model']['nodes'] if n['path']=='$.'+suffix);node['parameters'][key]=parameter(value)
            with self.subTest(key=key),self.assertRaises(ValueError):read(c)
    def test_an_uncontrolled_physical_parameter_cannot_change_across_the_grid(self):
        cases=[dict(test_id='Synthetic.'+str(i),**fixture(g)) for i,g in enumerate(r.GAINS)]
        cases[-1]['probe']['receiver_model_identity']['model']['nodes'][0]['parameters']['UncontrolledLeak']=parameter(2.)
        with self.assertRaises(ValueError):r.read_grid([c['test_id'] for c in cases],cases)
    def test_different_native_policy_and_forged_success_are_refused(self):
        c=fixture();c['probe']['evidence']['observation']['specification']['wave_assignment']='window_only'
        with self.assertRaises(ValueError):read(c)
        c=fixture();c['probe']['evidence']['observation']['valid']=True;c['feasibility']['wave_assignment_valid']=True
        with self.assertRaises(ValueError):read(c)
    def test_native_wave_values_must_match_the_recorded_soma(self):
        c=fixture();c['probe']['evidence']['observation']['burst_assignments'][0]['waves'][0]['raw_potential']=.005
        with self.assertRaises(ValueError):read(c)
    def test_a_second_reference_or_bank_write_cannot_pass_as_first_reference_only(self):
        for change in ('second','write','certificate'):
            c=fixture();report=c['feasibility']['managed_report']
            if change=='second':report['actual_presentations']=2
            elif change=='write':report['journal']=[dict(kind='candidate_measurement',parameter_changed=True)]
            else:report['final_certificate']={}
            with self.subTest(change=change),self.assertRaises(ValueError):read(c)
    def test_si_potential_labels_and_boolean_counters_are_refused(self):
        c=fixture();c['feasibility']['potential_units']='volts'
        with self.assertRaises(ValueError):read(c)
        c=fixture();c['feasibility']['managed_report']['actual_presentations']=True
        with self.assertRaises(ValueError):read(c)
    def test_json_nonfinite_numbers_are_refused(self):
        with self.assertRaises(ValueError):r.json_bytes(b'{"value":NaN}')
    def test_duplicate_json_keys_are_refused(self):
        with self.assertRaises(ValueError):r.json_bytes(b'{"complete":false,"complete":true}')
