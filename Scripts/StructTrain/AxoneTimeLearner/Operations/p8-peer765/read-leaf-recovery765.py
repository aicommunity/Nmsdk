"""Read all six saved D4 segment traces and reconstruct the qualified LT rule."""
from contextlib import redirect_stdout
import csv
import hashlib
import io
import math
from pathlib import Path
import struct
import sys
from types import SimpleNamespace
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer765-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_peer_closed_transport as transport
import p8_leaf_replay_archive as contract
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_saved_D4_LT_recovery765' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','compiler_allowed','new_claims_allowed','new_reservations_allowed',
        'parameter_tuning_allowed')),'saved_stream_only765')
ctx=support.PeerControl(765,Path(__file__),P,source_files=11)
OUT=D/'Reviews/p8-leaf765-recovery-reading-01';ARCHIVE=D/'NativeChecks'/contract.ATTEMPT
RAW='Docs/StructTrain/AxoneTimeLearner/Attempts/'
HEADER=['tick','time','Leaf1.Segment1_input','Leaf1.Segment1_output','Leaf1.Segment1_soma_sum_potential',
    'Leaf1.Delay1_input','Leaf1.Delay1_output','Leaf1.Segment2_input','Leaf1.Segment2_output','Leaf1.Segment2_soma_sum_potential',
    'Leaf1.Delay2_input','Leaf1.Delay2_output','Leaf1.Segment3_input','Leaf1.Segment3_output','Leaf1.Segment3_soma_sum_potential']


def bits(v):
    support.need(math.isfinite(v),'finite_scalar');return struct.pack('>d',v)


def scalar(node,key,kind):
    row=node['parameters'][key];data=row['data']
    support.need(row['binding'] is False and data['type']==kind,'exact_typed_parameter_'+key)
    value=data['value']
    if kind=='binary64':
        support.need(type(value) is str and len(value)==16,'binary64_hex_parameter')
        result=struct.unpack('>d',bytes.fromhex(value))[0];support.need(math.isfinite(result),'finite_parameter');return result
    if kind in ('signed_integer','unsigned_integer'):return int(value)
    support.need(kind=='boolean' and type(value) is bool,'boolean_parameter');return value


def qualify_profile(profile):
    support.need(profile['schema_version']==1,'typed_profile_schema')
    nodes={n['path']:n for n in profile['nodes']};caches={n['path']:n for n in profile['caches']}
    support.need(nodes['$']['class']=='NAxoneChainAndDelay' and nodes['$']['child_order']==
        ['Segment1','Delay1','Segment2','Delay2','Segment3'],'exact_three_segment_chain_order')
    result=[]
    for number in range(1,4):
        base='$.Segment'+str(number);segment=nodes[base];soma=nodes[base+'.Soma'];zone=nodes[base+'.LTZone']
        channels=[base+'.Soma.ExcChannel',base+'.Soma.InhChannel']
        support.need(segment['class']=='NAxoneSegment' and segment['child_order']==['Inertial','PosGenerator','Soma','LTZone'] and
            soma['class']=='NPMembraneBio' and soma['child_order']==['ExcSynapse1','InhSynapse1','ExcChannel','InhChannel'] and
            caches[base+'.Soma']['cached_channels']==channels and zone['class']=='P8ScientificNode','same_ordered_membrane_channels_before_LT')
        links=[row for row in profile['bindings'] if row['target']==base+'.LTZone:Inputs']
        support.need(links==[dict(kind='property_pointer',slot=str(i),source=ch+':Output',target=base+'.LTZone:Inputs')
            for i,ch in enumerate(channels)] and zone['aliases']==[],'LT_inputs_are_exact_same_two_ordered_scalar_channels')
        support.need(all(nodes[path]['frequency_hz']=='20000' and scalar(nodes[path],'TimeStep','unsigned_integer')==20000 and
            scalar(nodes[path],'Activity','boolean') is True for path in (base,base+'.Soma',base+'.LTZone',*channels)),
            'same_active_20kHz_calculation_clock')
        support.need(scalar(zone,'UseAveragePotential','boolean') is True and
            scalar(zone,'NumChannelsInGroup','signed_integer')==2 and
            scalar(zone,'UseLTZIntegtation','boolean') is scalar(zone,'UseSpikeStabilizer','boolean') is True,
            'actual_divisor_one_and_integrator_stabilizer_profile')
        threshold=scalar(zone,'Threshold','binary64');off=scalar(zone,'ThresholdOff','binary64');tau=scalar(zone,'TimeConstant','binary64')
        amplitude=scalar(zone,'PulseAmplitude','binary64')
        support.need(threshold>off==0. and tau>0. and amplitude==1.,'actual_positive_threshold_time_and_unit_amplitude')
        result.append(dict(segment='Leaf1.Segment'+str(number),input_column=2+5*(number-1),output_column=3+5*(number-1),
            soma_column=4+5*(number-1),threshold=threshold,threshold_off=off,time_constant_s=tau,pulse_amplitude=amplitude,
            frequency_hz=20000,LT_input_divisor=1,ordered_channel_paths=channels,initial_LT_potential=0.,initial_output=0.))
    return result


def step(p,previous_y,neural,parameters):
    incoming=-parameters['threshold'] if previous_y>0. else neural
    following=p+(incoming-p)/(parameters['time_constant_s']*parameters['frequency_hz'])
    if following>=parameters['threshold']:output=parameters['pulse_amplitude']
    elif following<parameters['threshold_off']:output=0.
    else:output=previous_y
    return following,output


def read_condition(study,condition,parameters):
    from Scripts.StructTrain.AxoneTimeLearner.framed_artifacts import FramedArtifactReader
    from p8_scientific_dense_reading import Events
    data=study.json(condition+'.json');record=data['trace'];reader=FramedArtifactReader(study.root/record['path'],record)
    rows=csv.reader(reader.lines());support.need(next(rows,None)==HEADER,'exact_saved_D4_columns')
    state=[dict(p=0.,y=0.,conditional_p=0.,previous_actual=0.,fault_p=10*r['threshold'],fault_y=0.,
        output_differences=0,conditional_output_differences=0,first_differences=[],fault_differences=0,
        potential_min=math.inf,potential_max=-math.inf,neural_min=math.inf,neural_max=-math.inf,
        digest=hashlib.sha256(),fault_digest=hashlib.sha256(),input_events=Events(),actual_events=Events(),predicted_events=Events(),
        onsets=[],history=[]) for r in parameters]
    trace=OUT/(condition+'-reconstructed.csv');samples=0;single_ulp_changes=0
    with trace.open('x',encoding='ascii',newline='') as stream:
        writer=csv.writer(stream,lineterminator='\n');header=['tick','time']
        for r in parameters:header.extend([r['segment']+'_'+key for key in ('input','actual_output','membrane_sum','reconstructed_LT_potential',
            'reconstructed_output','conditional_LT_potential')])
        writer.writerow(header)
        for cells in rows:
            support.need(samples<30001 and len(cells)==15,'complete_bounded_D4_rows')
            values=[float(v) for v in cells]
            support.need(values[0]==samples and all(math.isfinite(v) for v in values),'finite_ordered_saved_values')
            derived=[samples,values[1]]
            for n,(r,s) in enumerate(zip(parameters,state)):
                neural=values[r['soma_column']];actual=values[r['output_column']];incoming=values[r['input_column']]
                support.need(actual in (0.,r['pulse_amplitude']),'actual_binary_segment_output')
                before_p=s['p'];before_y=s['y']
                p,y=step(before_p,before_y,neural,r)
                cp,cy=step(s['conditional_p'],s['previous_actual'],neural,r)
                fp,fy=step(s['fault_p'],s['fault_y'],neural,r)
                if bits(y)!=bits(actual):
                    s['output_differences']+=1
                    if len(s['first_differences'])<32:s['first_differences'].append(dict(tick=samples,actual=actual,predicted=y,
                        previous_potential=before_p,reconstructed_potential=p,membrane_sum=neural))
                s['conditional_output_differences']+=bits(cy)!=bits(actual);s['fault_differences']+=bits(fy)!=bits(actual)
                raw=bits(p);changed=bits(math.nextafter(p,math.inf)) if samples==0 and n==0 else raw
                s['digest'].update(raw);s['fault_digest'].update(changed);single_ulp_changes+=raw!=changed
                s['potential_min']=min(s['potential_min'],p);s['potential_max']=max(s['potential_max'],p)
                s['neural_min']=min(s['neural_min'],neural);s['neural_max']=max(s['neural_max'],neural)
                if actual>.5 and s['previous_actual']<=.5:
                    s['onsets'].append(dict(tick=samples,time_ms=values[1]*1000,input=incoming,membrane_sum=neural,
                        previous_actual_output=s['previous_actual'],previous_reconstructed_output=before_y,
                        previous_reconstructed_potential=before_p,reconstructed_potential=p,threshold=r['threshold']))
                s['input_events'].observe(samples,incoming);s['actual_events'].observe(samples,actual);s['predicted_events'].observe(samples,y)
                s.update(p=p,y=y,conditional_p=cp,previous_actual=actual,fault_p=fp,fault_y=fy)
                # All rows remain in the server derivative. The bounded excerpt
                # supports later plotting and is never substituted for this full read.
                if 750<=samples<=1400:s['history'].append([samples,values[1],incoming,actual,neural,p,y])
                derived.extend([incoming,actual,neural,p,y,cp])
            writer.writerow(derived);samples+=1
    support.need(samples==30001 and single_ulp_changes==1,'full_rows_and_exact_in_memory_ULP_control')
    reader.verification();study.accept_frame(record);results=[]
    for n,(r,s) in enumerate(zip(parameters,state)):
        inputs=s['input_events'].finish(samples);actual=s['actual_events'].finish(samples);predicted=s['predicted_events'].finish(samples)
        support.need(s['fault_differences']>0,'wrong_initial_state_detected_without_parameter_tuning')
        last_end=max(e['end_tick'] for e in inputs)
        for onset in s['onsets']:
            preceding=[e['end_tick'] for e in inputs if e['end_tick']<=onset['tick']]
            onset.update(last_input_end_before_onset=max(preceding) if preceding else None,
                onset_after_whole_input_packet=onset['tick']>=last_end)
        results.append(dict(segment=r['segment'],samples=samples,output_scalars_compared=samples,
            output_differences=s['output_differences'],conditional_output_differences=s['conditional_output_differences'],
            first_differences=s['first_differences'],all_outputs_bit_equal=s['output_differences']==0,
            actual_input_events=inputs,actual_output_events=actual,reconstructed_output_events=predicted,onsets=s['onsets'],
            reconstructed_potential_range=dict(minimum=s['potential_min'],maximum=s['potential_max']),
            recorded_membrane_sum_range=dict(minimum=s['neural_min'],maximum=s['neural_max']),
            reconstructed_potential_binary64_sha256=s['digest'].hexdigest(),
            wrong_initial_potential_output_differences=s['fault_differences'],
            ULP_control_detected=s['digest'].hexdigest()!=s['fault_digest'].hexdigest() if n==0 else None))
    support.save(OUT/(condition+'-plot-excerpt.json'),dict(derived=True,measured_LT_potential=False,
        columns=['tick','time_s','segment_input','actual_segment_output','recorded_membrane_sum','reconstructed_LT_potential','reconstructed_output'],
        segment_excerpts=[dict(segment=r['segment'],rows=s['history']) for r,s in zip(parameters,state)]))
    return dict(complete=True,condition=condition,samples=samples,dense_scalars_read=samples*15,segments=results,
        all_segment_outputs_bit_equal=all(r['all_outputs_bit_equal'] for r in results),
        full_derived_trace=support.ref(trace),framed_verification=reader.verification(),ULP_control_changed_scalars=single_ulp_changes)


def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,new_claims_created=False,new_reservations_created=False,
        parameter_tuning_performed=False,measured_LT_potential_available=False,causal_intervention_performed=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        for name in ('owner.json','verification.json'):
            path=C/'p8-peer764-aqua3060-01'/name
            support.need(path.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+'p8-closed763764-activity728/764/'+name),
                'exact_closed764_evidence')
        checked=support.read(C/'p8-peer764-aqua3060-01/verification.json')
        support.need(checked['complete'] is checked['independent_closed_archive_verified'] is True and
            support.natural(support.read(C/'p8-peer764-aqua3060-01/owner.json')),'accepted_independent_D4_archive')
        sealer=support.load('recovery765_sealer',OWN/'Seal-Server15Attempt.py')
        pointer=D/'Seals'/contract.ATTEMPT/'pointer.archive.json'
        support.need(support.record(pointer)==P['archive_pointer'],'same_closed_D4_archive_pointer')
        args=SimpleNamespace(data_root=D,archive_id='7d37d9df-beda-4bdd-9cc2-7068e364f154',maximum_bytes=1024**3,
            maximum_files=10000,verify_pointer=pointer)
        with redirect_stdout(io.StringIO()):sealer.verify(args)
        before,total=transport.inventory(ARCHIVE,1024**3,10000)
        runtime=support.read(ARCHIVE/'execution-context/runtime.json')
        support.need(runtime['build_flags']['compiled_library_basis_pulse']==P['compiled_pulse_basis'],'actual_compiled_library_code_basis')
        sources=[]
        for item in P['source_code_records']:
            repo=C.parent/'nmsdk-axone-sdks/686dbaf1'/item['repository']
            support.need(ctx.command('-C',str(repo),'rev-parse','HEAD').decode().strip()==item['revision'],'actual_qualified_SDK_revision')
            raw=ctx.blob(repo,item['revision'],item['name'])
            support.need(dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())==item['record'],'same_source_code_as_compiled_basis')
            if item['name']=='Core/NPulseChannelCommon.cpp':
                support.need(b'Output.Assign(1,1,0.0);' in raw,'factory_scalar_channel_output')
            sources.append(item)
        protected=D/'Reviews/p8-detached-leaf756-runtime-admission-01/protected-inputs.json'
        support.need(protected.read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],RAW+'p8-admission756/protected-inputs.json'),
            'exact_qualified_compilation_input_index')
        index=support.read(protected);header=ctx.blob(ctx.receiver,own['root_commit'],'Tests/Integration/Support/AxoneP8ScientificModel.h')
        matches=[(Path(path),row) for path,row in index.items() if Path(path).name=='AxoneP8ScientificModel.h']
        support.need(1<=len(matches)<=3 and all(support.record(path)==row and path.read_bytes().replace(b'\r\n',b'\n')==
            header.replace(b'\r\n',b'\n') for path,row in matches),'actual_compiled_constructor_uses_NPulseLTZone')
        support.need(b'dynamic_pointer_cast<NPulseLTZone>' in header and b'"NPLTZone"' in header,'typed_LT_implementation_of_recorded_class_image')
        context=C/'p8-reader607-context-frozen-01';proof=support.read(context/'verification.json')
        support.need(support.record(context/'verification.json')==P['context_proof'] and
            support.record(context/'owner.json')==P['context_owner'] and proof['complete'] is True and
            support.natural(support.read(context/'owner.json')),'qualified607_context')
        import p8_cohort_independent_reading as loader
        loader.load_reader_context(context/'modules',proof['records'])
        from p8_scientific_artifact_reading import Study
        study=Study(ARCHIVE/'native-gate/native/P8ConductionLeafReplayDiagnostic')
        profile=study.json('leaf-physical-profile.json');parameters=qualify_profile(profile)
        support.save(OUT/'qualified-parameters.json',dict(complete=True,parameters=parameters,sources=sources,
            constructor_header_sha256=hashlib.sha256(header).hexdigest(),physical_profile_sha256=study.named('leaf-physical-profile.json')['raw_sha256'],
            membrane_sum_is_LT_neural_input=True,qualified_channel_order=True,initial_potential_and_output_from_Reset=True,
            existing_default_synapse_children_do_not_establish_a_synaptic_cause=True))
        cases=[read_condition(study,name,parameters) for name in ('A','B')]
        result=dict(complete=True,conditions=cases,all_180006_outputs_bit_equal=all(c['all_segment_outputs_bit_equal'] for c in cases),
            compared_segment_output_scalars=180006,dense_scalars_read=900030,measured_LT_potential_available=False,
            reconstructed_LT_potential_is_derived=True,parameter_tuning_performed=False,causal_intervention_performed=False,
            events_discarded=False,models_executed=False,potential_units='arbitrary_model_units')
        support.save(OUT/'recovery-reading.json',result);support.save(OUT/'study-byte-reading.json',study.remaining_bytes())
        with redirect_stdout(io.StringIO()):sealer.verify(args)
        support.need(transport.inventory(ARCHIVE,1024**3,10000)[0]==before and
            all(support.record(context/'modules'/n)==r for n,r in proof['records'].items()),'primary_and_context_unchanged')
        support.need(transport.inventory(OUT,P['maximum_output_bytes'],128)[1]<=P['maximum_output_bytes'],'finite_derived_output')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            reading=support.ref(OUT/'recovery-reading.json'),parameters=support.ref(OUT/'qualified-parameters.json'),
            all_180006_outputs_bit_equal=result['all_180006_outputs_bit_equal'],primary_unchanged=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
