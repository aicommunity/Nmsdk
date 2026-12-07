"""Metadata/reader failure contracts only; these fixtures are not native proof.

No component, numerical integrator, subprocess or training run is executed here.
Real six-preflight/48-control acceptance is a separate server requirement.
"""
from copy import deepcopy
import hashlib
import json
import struct
import unittest

from .. import stock_gen_psi_matrix as subject
from ..model_identity import canonical_model_sha256 as digest
from ..native_evidence import EvidenceError
from .test_composite_configuration import configuration


def signed(value):
    value = deepcopy(value); value.pop('sha256', None); value['sha256'] = digest(value)
    return value


def sources():
    """Wire metadata with an unavailable archive reference, never image evidence."""
    result = {}
    for topology in subject.TOPOLOGIES:
        branch = topology == 'Branch'
        c = configuration(branch=branch, n=4)
        c.update(schema_version=9, terminal_base_schema_version=8,
            invalid_measurement_recovery='advance_rejected_candidate_window',
            terminal_selection=dict(schema_version=1, maximum_wall_seconds=30),
            duration=1.8, maximum_samples=3605, maximum_sample_gap=.0005,
            maximum_model_seconds=10000, maximum_wall_seconds=32400,
            maximum_invalid_reference_probes=0)
        m = c['model']
        m.update(schema_version=2, initial_threshold=100., neuron_class=subject.SOURCE_CLASS,
            dataset_class='NDatasetMatrix', neuron_structure_mode=2, normalization='N1',
            inputs=[dict(attachment=1, synapses=1, resistance=86e6) for _ in range(4)],
            initial_isi=[.01,.08,.16,.24], maximum_cable_length=256,
            preserve_allocated_cable=False, maximum_resistance_ratio=1000.,
            scale_inhibition_with_input=True)
        c['search'].update(maximum_candidates_per_input=8, maximum_probes=160,
            maximum_edits=1280, maximum_sweeps=1, maximum_invalid_observations=4)
        c['search']['bounds'] = [dict(minimum_length=1, maximum_length=256,
            minimum_synapses=1, maximum_synapses=1, minimum_resistance=1e6, maximum_resistance=86e6)
            for _ in range(3)]+[dict(minimum_length=1, maximum_length=1, minimum_synapses=1,
                maximum_synapses=1, minimum_resistance=86e6, maximum_resistance=86e6)]
        c['windows'] = [dict(begin=a,end=b) for a,b in ((.009,.05),(.089,.13),(.249,.29),(.489,.53))]
        composite = c['composite_measurement']; composite.update(schema_version=2,
            method_id='declared-window-basin-necessity-v1')
        composite['context_policy'].update(maximum_samples=3605, maximum_total_samples=21630,
            baseline_absolute=1e-12, repeatability_absolute=1e-10, time_comparison_tolerance=1e-10)
        composite['geometry_policy'].update(maximum_samples=3605, maximum_total_samples=21630,
            repeatability_absolute=1e-10)
        composite['candidate_window_policy'] = dict(schema_version=2,
            policy_id='declared-native-envelope-window-v2', coordinate_mode='declared_native_frame_interval',
            seed_rule='immutable_reference_full_before', proposals_per_logical_request=1,
            maximum_feature_terms=4096, inputs=[dict(base_left_guard_frames=0, base_right_guard_frames=0,
                capacitance_change_guard_frames=0, delay_frames_per_segment=0, hard_first_frame=0,
                hard_last_frame=3600, length_guard_frames=0, maximum_window_frames=3601,
                resistance_change_guard_frames=0, synapse_count_guard_frames=0) for _ in range(4)])
        job = signed(dict(kind='timelearner_native_training_job', schema_version=1,
            owner_class='NNeuronTimeLearner'+('Branch' if branch else ''), implementation_id='metadata-fixture-only',
            configuration=c, profile_archives=[dict(sha256=subject.SOURCE_PROFILE_SHA256)],
            optional_modes=dict(sync_capacitance_trim=0,post_train_tuning=False,auto_calibrate_threshold=False),
            calculate_mode=0, structure_build_mode=1, maximum_model_ticks=20000002))
        result[topology] = json.dumps(job, allow_nan=False).encode()
    return result


def declare(raw=None, **kwargs):
    raw = sources() if raw is None else raw
    return subject.declare_matrix(raw, 'metadata-contract',
        profile_family_intervention=kwargs.get('intervention', subject.PROFILE_FAMILY_INTERVENTION),
        expected_source_file_sha256=kwargs.get('hashes', {k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}))


def prop(value):
    if type(value) is bool: data = dict(type='boolean',value=value)
    elif type(value) is int: data = dict(type='unsigned_integer',value=str(value))
    elif type(value) is str: data = dict(type='utf8',value=value)
    else: data = dict(type='binary64',value=struct.pack('>d',value).hex())
    return dict(binding=False,data=data,mask='257')


def identity(variant='Gen', branch=False):
    """A minimal semantic reader fixture, deliberately no real bindings/runtime."""
    suffix = variant if variant != 'Gen' else ''
    def node(path, cls, parameters):
        return dict(path=path, **{'class':cls}, frequency_hz='2000', child_order=[], aliases=[],
                    parameters={k:prop(v) for k,v in dict(TimeStep=2000,**parameters).items()})
    rows = [node('$', subject.CLASSES[variant], dict(UseElementDefaults=False,
        LTMembraneClassName='', MembraneCapacity=0., MembraneClassName='NPMembraneBio'+suffix)),
        node('$.LTZone','NPulseLTZoneThreshold',dict(Threshold=100.))]
    for prefix in ('Soma','Dendrite'):
        for i in range(1, 2 if branch else 5):
            path = '$.'+prefix+str(i)+('_1' if prefix == 'Dendrite' else '')
            rows.append(node(path,'NPMembraneBio'+suffix,dict(SynapseClassName='NPSynapseBio'+suffix)))
            for role in ('Exc','Inh'):
                rows.append(node(path+'.'+role+'Synapse1','NPSynapseBio'+suffix,
                    dict(UsePresynapticInhibition=variant!='Gen', InhibitionCoeff=subject.COEFFICIENTS[variant],
                        Resistance=86e6, SecretionTC=.001, DissociationTC=.005, TypicalPulseDuration=.001,
                        PulseAmplitude=1., UsePulseSignal=True)))
                rows.append(node(path+'.'+role+'Channel','NP'+role+'ChannelBio',
                    dict(Capacity=1e-9, Resistance=1e7, RestingResistance=1e7, FBResistance=1e7)))
    model = dict(nodes=rows,bindings=[])
    return dict(kind='semantic_model_identity',schema_version=2,valid=True,diagnostics=[],model=model,sha256=digest(model))


def corrupt(value, path, field, new_value):
    changed = deepcopy(value)
    node = next(n for n in changed['model']['nodes'] if n['path']==path)
    node['parameters'][field] = prop(new_value)
    changed['sha256'] = digest(changed['model'])
    return changed


class StockPsiDeclaration(unittest.TestCase):
    def test_six_exact_cases_preserve_source_bytes_and_explicit_family_intervention(self):
        raw = sources(); before = deepcopy(raw); jobs, report = declare(raw)
        self.assertEqual(raw,before); self.assertEqual(set(jobs),set(subject.CASE_IDS))
        self.assertEqual(report['profile_family_intervention']['id'],subject.PROFILE_FAMILY_INTERVENTION)
        self.assertTrue(report['profile_family_intervention']['prior_fast3_run_is_not_a_matched_stock_Gen_baseline'])
        self.assertFalse(report['native_execution_verified']); self.assertFalse(report['effective_model_verified'])
        for topology in subject.TOPOLOGIES:
            original = json.loads(raw[topology])
            self.assertEqual(report['source_original'][topology]['original_job_sha256'],original['sha256'])
            self.assertEqual(report['source_original'][topology]['original_file_sha256'],hashlib.sha256(raw[topology]).hexdigest())
        for name,job in jobs.items():
            self.assertEqual(job['profile_archives'],[])
            self.assertEqual(job['configuration']['schema_version'],9)
            self.assertEqual(job['configuration']['terminal_base_schema_version'],8)
            self.assertEqual(job['configuration']['run_id'],'metadata-contract/'+name)

    def test_profile_family_change_cannot_be_implicit_or_mislabeled(self):
        for value in (None,False,'','stock','same-physics'):
            with self.subTest(value=value),self.assertRaisesRegex(EvidenceError,'explicit_profile_family'):
                declare(intervention=value)

    def test_raw_source_change_cannot_hide_behind_original_semantic_hash(self):
        raw = sources(); hashes={k:hashlib.sha256(v).hexdigest() for k,v in raw.items()}
        raw['Classic'] += b' '
        with self.assertRaisesRegex(EvidenceError,'source_file_changed'):declare(raw,hashes=hashes)

    def test_duplicate_source_key_is_rejected_before_json_projection(self):
        raw = sources(); raw['Classic']=raw['Classic'].replace(b'{',b'{"schema_version":1,',1)
        with self.assertRaisesRegex(EvidenceError,'duplicate_source_key'):declare(raw)

    def test_unsupported_schema_or_legacy_window_is_not_repaired(self):
        for edit in (lambda j:j.update(schema_version=2),
            lambda j:j['configuration'].update(schema_version=8),
            lambda j:j['configuration'].update(terminal_base_schema_version=7),
            lambda j:j['configuration']['composite_measurement']['candidate_window_policy'].update(schema_version=1)):
            raw=sources(); job=json.loads(raw['Classic']); edit(job); raw['Classic']=json.dumps(signed(job)).encode()
            with self.assertRaises(EvidenceError):declare(raw)

    def test_pair_cannot_differ_in_an_unannounced_protocol_factor(self):
        raw=sources(); job=json.loads(raw['Branch']); job['configuration']['protocol_revision']+='-other'
        raw['Branch']=json.dumps(signed(job)).encode()
        with self.assertRaisesRegex(EvidenceError,'source_pair_has_other_factors'):declare(raw)

    def test_changing_physics_family_at_source_is_rejected(self):
        raw=sources(); job=json.loads(raw['Classic']); job['configuration']['model']['neuron_class']='NSPNeuronGen'
        raw['Classic']=json.dumps(signed(job)).encode()
        with self.assertRaisesRegex(EvidenceError,'source_model_contract'):declare(raw)

    def test_controls_have_distinct_signed_jobs_and_no_search_or_import_fields(self):
        jobs,_=declare(); probes=subject.application_probe_jobs(jobs[subject.CASE_IDS[0]])
        self.assertEqual(len(probes),8); self.assertEqual(len({p['sha256'] for p in probes.values()}),8)
        for p in probes.values():
            self.assertEqual(p['schema_version'],1); self.assertNotIn('source_stopped',p)
            self.assertNotIn('channel_diagnostics',p); self.assertNotIn('search',p)
            self.assertEqual(p['maximum_wall_seconds'],900)


class StockPsiReadback(unittest.TestCase):
    def test_fixture_comparison_remains_data_consistency_without_native_authority(self):
        for branch in (False,True):
            report=subject.compare_initial_triplet({v:identity(v,branch) for v in subject.VARIANTS},branch=branch)
            self.assertTrue(report['declared_PSI_delta_only']); self.assertFalse(report['native_execution_verified'])
            self.assertIsNone(report['scientific_verdict'])

    def test_hash_consistent_psi_corruption_is_not_a_negative_scientific_result(self):
        for field,value in (('UsePresynapticInhibition',False),('InhibitionCoeff',0.),
                             ('DissociationTC',.002),('Resistance',43e6)):
            altered=corrupt(identity('Preinh2_5'),'$.Dendrite1_1.ExcSynapse1',field,value)
            with self.subTest(field=field),self.assertRaises(EvidenceError):
                subject.audit_initial_identity(altered,'Preinh2_5',branch=False)

    def test_unrelated_feedback_or_binding_change_cannot_be_normalized_away(self):
        data={v:identity(v) for v in subject.VARIANTS}
        data['Preinh10_0']=corrupt(data['Preinh10_0'],'$.Soma1','FeedbackGain',.5)
        with self.assertRaisesRegex(EvidenceError,'other_effective_factor'):
            subject.compare_initial_triplet(data,branch=False)
        data={v:identity(v) for v in subject.VARIANTS}
        data['Preinh2_5']['model']['bindings'].append(dict(source='different',target='different',kind='fixture'))
        data['Preinh2_5']['sha256']=digest(data['Preinh2_5']['model'])
        with self.assertRaisesRegex(EvidenceError,'other_effective_factor'):
            subject.compare_initial_triplet(data,branch=False)

    def test_missing_dormant_role_duplicate_path_and_wrong_clock_fail(self):
        for kind in ('missing','duplicate','clock'):
            data=identity('Preinh10_0',True)
            if kind=='missing':data['model']['nodes']=[n for n in data['model']['nodes'] if n['path']!='$.Soma1.InhSynapse1']
            elif kind=='duplicate':data['model']['nodes'].append(deepcopy(data['model']['nodes'][0]))
            else:data=corrupt(data,'$.Soma1.InhChannel','TimeStep',20000)
            data['sha256']=digest(data['model'])
            with self.subTest(kind=kind),self.assertRaises(EvidenceError):
                subject.audit_initial_identity(data,'Preinh10_0',branch=True)

    def test_true_parent_defaults_are_rejected(self):
        data=corrupt(identity(),'$','UseElementDefaults',True)
        with self.assertRaises(EvidenceError):subject.audit_initial_identity(data,'Gen',branch=False)


class StockPsiWaveformContract(unittest.TestCase):
    def test_synthetic_numeric_difference_has_no_physics_or_classification_claim(self):
        gen=[[0.,0.,0.],[.0005,1.,.002],[.001,0.,.001]]
        psi=[[0.,0.,0.],[.0005,1.,.001],[.001,0.,.0005]]
        result=subject._waveform_metrics(gen,psi,deepcopy(psi),deepcopy(gen))
        self.assertTrue(result['numerical_response_difference'])
        self.assertNotIn('native_execution_verified',result); self.assertNotIn('scientific_verdict',result)
        self.assertFalse(subject._waveform_metrics(gen,gen,gen,gen)['numerical_response_difference'])

    def test_repeat_noise_input_change_and_nonfinite_samples_cannot_prove_effect(self):
        gen=[[0.,0.,0.],[.0005,1.,.002]]; psi=[[0.,0.,0.],[.0005,1.,.001]]
        noisy=deepcopy(psi); noisy[1][2]=.004
        self.assertFalse(subject._waveform_metrics(gen,psi,noisy,gen)['numerical_response_difference'])
        for field,value in ((0,.001),(1,0.),(2,float('nan'))):
            bad=deepcopy(psi);bad[1][field]=value
            with self.assertRaises(EvidenceError):subject._waveform_metrics(gen,psi,bad,gen)

    def test_public_dynamic_acceptance_requires_manifest_population_not_samples(self):
        jobs,_=declare()
        with self.assertRaisesRegex(EvidenceError,'control_cases'):
            subject.audit_dynamic_controls(jobs,{'samples':[[0,1,2]]},preflight_manifests={})
        with self.assertRaises(FileNotFoundError):
            subject.audit_preflight('this-is-not-a-native-run-manifest.json',jobs[subject.CASE_IDS[0]])
