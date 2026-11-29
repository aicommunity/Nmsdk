"""Publish the fixed physical local-learning recipes; never execute a model."""
from __future__ import annotations
import hashlib
import argparse
import json
from pathlib import Path
import re

ROOT=Path(__file__).resolve().parents[3]
SUITES={
    'AxoneLocalPhysicalCheck':('Test_PulseLib_AxoneLocalTraining.cpp',8,'TEST_F'),
    'AxoneLocalTimingRule':('Test_PulseLib_AxoneLocalTimingRule.cpp',11,'TEST'),
    'AxoneManagedTrainingCheck':('Test_PulseLib_AxoneManagedTraining.cpp',8,'TEST_F'),
    'AxoneTimeLearner':('Test_PulseLib_AxoneTimeLearner.cpp',8,'TEST_F'),
    'AxoneReceiverEdit':('Test_PulseLib_AxoneReceiverEdit.cpp',8,'TEST_F'),
    'AxoneNativeProbeCheck':('Test_PulseLib_AxoneNativeProbe.cpp',10,'TEST_F'),
}

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--version',type=int,choices=(1,2),default=2)
    version=parser.parse_args().version
    ids=[];records=[]
    paths=[*(f'Tests/Integration/Libraries/{file}' for file,_,_ in SUITES.values()),
        'Tests/Integration/Libraries/CMakeLists.txt',
        'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py',
        *('Libraries/Nmsdk-PulseLib/Core/'+name for name in (
            'NNeuronAxoneTimeLearner.h','NNeuronAxoneTimeLearner.cpp',
            'TimeLearner/AxoneLocalTraining.h','TimeLearner/AxoneLocalTraining.cpp',
            'TimeLearner/AxoneLocalTimingRule.h','TimeLearner/AxoneLocalTimingRule.cpp',
            'TimeLearner/AxoneNativeProbe.h','TimeLearner/AxoneNativeProbe.cpp',
            'TimeLearner/AxoneManagedTraining.cpp','TimeLearner/FinalVerification.cpp',
            'TimeLearner/ProbeObservation.cpp','TimeLearner/ModelIdentity.cpp','NAxoneDelay.cpp'))]
    for path in paths:
        payload=(ROOT/path).read_bytes().replace(b'\r\n',b'\n')
        records.append({'workspace_path':path,'canonical_lf_bytes':len(payload),
                        'canonical_lf_sha256':hashlib.sha256(payload).hexdigest()})
        for suite,(file,count,macro) in SUITES.items():
            if not path.endswith('/'+file):continue
            cases=re.findall(macro+r'\(\s*'+suite+r',\s*(\w+)\)',payload.decode())
            if len(cases)!=count:raise ValueError('local learning inventory changed: '+suite)
            ids.extend(suite+'.'+name for name in cases)
    if len(ids)!=53 or len(set(ids))!=53:raise ValueError('local learning inventory is not unique')
    names=[value.split('.',1)[1] for value in ids if value.startswith('AxoneLocalPhysicalCheck.')]
    cases=[]
    for name in names:
        m=3 if name.startswith('IdenticalPlasticPaths') else 2
        learning=2 if m==3 else 1
        cases.append({'id':'AxoneLocalPhysicalCheck.'+name,'path_count':m,'source_event_count':m,
            'source_isi_s':[.01]+[.08]*(m-1),'maximum_presentations':2*m+learning,'learning_presentations':learning,
            'feedback_mode':'receiver_activity' if name.startswith('ReceiverActivity') else 'physical_teacher',
            'plasticity_enabled':not name.startswith(('FrozenPlasticity','FrozenManually')),
            'shared_feedback_route':m==3,'initial_first_delay_s':.082 if name.startswith('FrozenManually') else .002,
            'scope':'Full fixed attempt' if name.startswith(('PhysicalTeacher','FrozenPlasticity','ReceiverActivity','IdenticalPlasticPaths','FrozenManually')) else 'Intentional invalid observation or authority boundary'})
    value={'kind':'axone_local_training_contract','schema_version':1,'protocol_id':f'P5-local-training-v{version}',
        'status':'source_prepared','test_target':'Test_PulseLib_StorageComponents','expected_test_ids':ids,'source_records':records,
        'new_physical_cases':8,'pure_local_rule_regressions':11,'managed_and_authority_regressions':34,'cases':cases,
        'physical_fixture':{'frequency_hz':2000,'window_end_tick':600,'samples_per_presentation':601,
            'source_class':'NPulseGeneratorTransit','dataset_class':'NDatasetMatrix','source_amplitude':1.,'pulse_width_s':.001,
            'source_repeat_delay_s':2.,'whole_packet_on_every_path':True,
            'tree':'One NAxoneChain stem node, M private three-node NAxoneChainAndDelay leaves.',
            'node_channel_capacity_f':1e-9,'node_lt_time_constant_s':.00144,'initial_internode_delay_s':.002,
            'maximum_private_delay_s':.1,'editable_internode':1,'fixed_reference':'last path',
            'receiver_channel_capacity_f':1e-9,'receiver_threshold':1.,'receiver_feedback_gain':2.,
            'receiver_synapses_per_bank':1,'receiver_synaptic_resistance_ohm':86e6,
            'amplitude_absolute_tolerance':1e-5,'amplitude_relative_tolerance':0.,'sync_tolerance_s':.0001,
            'scope':'Sparse subthreshold engineering; no acceptance of the main C=25 pF, M=4 carrier or scientific convergence.'},
        'feedback':{'teacher_source':'Separate ordinary one-shot NDatasetMatrix/NPulseGeneratorTransit; one physical output for all terminals.',
            'teacher_first_isi_s':.03,'teacher_amplitude':1.,'teacher_width_s':.001,
            'self_source':'Actual NPulseNeuron.Output; silence remains zero feedback.',
            'delivery':'Actual NAxoneDelay nodes outside the axonal tree, scheduled after the origin and before the trainer.',
            'route_delay_s':.002,'threshold':.5},
        'rule':{'trace_time_constant_s':.02,'learning_rate_s':.005,'desired_lead_s':.001,'declared_feedback_latency_s':.002,
            'kernel':'eta * ((t_feedback-t_arrival-desired_lead-feedback_latency)/tau) * exp(-abs(t_feedback-t_arrival)/tau)',
            'pair_policy':'All actual arrival/feedback pairs through exact exponential traces, with coincident edges batched once.',
            'updates':'Sum unquantized increments over the entire window; one batch commit at the closed boundary.',
            'quantization':'Retain fractional latent ticks across local presentations, clip to [1,maximumDelayTicks], round floor(x+0.5). Last path fixed.',
            'reset':'Fresh traces and native physics at every presentation; persistent delay and latent state retained.',
            'excluded_inputs':['source ISI','pulse ordinal','target vector','somatic peak','class label','final residual']},
        'verification':{'sequence':'M initial independent reference presentations, exactly L local presentations, M fresh final presentations.',
            'diagnostics':'Missing/ambiguous somatic assignment does not choose an update or shorten local learning; physical loss, invalid numbers or changed context stop.',
            'acceptance':'IsTrained requires the complete fresh Exact certificate and unchanged source, axonal, receiving and feedback contexts.',
            'missing_initial_reference':'Preserve complete local physical learning and final diagnostics; issue no certificate.',
            'normalization':'Frozen banks; no Ns or Rs update.',
            'authority':'The existing NNeuronAxoneTimeLearner private-delay lease registry, with batched rollback-protected edits.'},
        'capture':{'directory':'AxoneLocalTraining','per_trial':['complete 601-row CSV','native evidence and full typed physical identities JSON'],
            'attempt':'attempt.json: initial/final phases, all local edge traces, all increments, batch edits, model epochs and final certificate when available',
            'columns':'tick,time,source,path1..M,soma1..M,lt_input,neuron_output,feedback_origin,feedback1..M'},
        'maximum_wall_seconds':7200,'maximum_memory_bytes':2*1024**3,'maximum_expected_primary_bytes':512*1024**2,
        'native_execution_performed':False,'scientific_result':None,'classification':False,
        'limitations':['A phenomenological eligibility-trace delay rule, not a biophysical myelination or axonal geometry model.',
            'A delivered teacher is an external physical training signal; receiver-only feedback can be absent and supplies no invented target.',
            'Whole packets create competing pairs. Identical paths under common feedback remain symmetric; no ordinal specialization is claimed.',
            'Reset-based engineering protocol does not establish continuous P7 learning, structural P5 training or shared P8 authority.',
            'Source preparation requires server compilation, native execution, independent primary-data analysis and actual figure QA.']}
    target=ROOT/f'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P5-local-training-v{version}.json'
    payload=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    if target.exists() and target.read_bytes()!=payload:raise FileExistsError('publish a new local protocol version')
    target.write_bytes(payload)
    print(json.dumps({'source_native_cases':len(ids),'model_execution_performed':False}))

if __name__=='__main__':main()
