"""Independent full D4 trace reading; never execute or repeat the model."""
import csv
import hashlib
import itertools
import math
from pathlib import Path
import struct
import sys
import traceback
sys.dont_write_bytecode=True
C=Path(r'C:\Projects\nmsdk-axone-control');D=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
OWN=C/'p8-peer761-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_peer_closed_transport as transport
P=support.read(OWN/'protocol.json');GIB=1024**3
support.need(P['kind']=='axone_P8_D4_full_independent_reading761' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','compiler_allowed','new_claims_allowed','new_reservations_allowed')),
    'read_only761')
ctx=support.PeerControl(761,Path(__file__),P,source_files=7)
OUT=D/'Reviews/p8-leaf761-independent-reading-01';PRIMARY=D/'Reviews/p8-leaf760-two-stream-01'
PREP=D/'Reviews/p8-leaf-replay753-preparation-01'
ID='AxoneP8LeafReplay.SavedBoundaryStreamsOnDetachedLeaf'
HEADER=['tick','time']
SITES=[]
for n in range(1,4):
    site='Leaf1.Segment'+str(n);SITES.append((site,len(HEADER),len(HEADER)+2))
    HEADER.extend([site+'_input',site+'_output',site+'_soma_sum_potential'])
    if n<3:
        site='Leaf1.Delay'+str(n);SITES.append((site,len(HEADER),None));HEADER.extend([site+'_input',site+'_output'])


def bits(v):
    support.need(math.isfinite(v),'finite_scalar');return struct.pack('>d',v)


def inputs(path,record,decoded):
    support.need(support.record(path)=={k:record[k] for k in ('bytes','sha256')},'exact_prepared_input')
    values=[];digest=hashlib.sha256()
    with path.open(encoding='ascii',newline='') as stream:
        rows=csv.reader(stream);support.need(next(rows,None)==['tick','input_binary64_big_endian'],'input_header')
        for row in rows:
            support.need(len(values)<30001 and len(row)==2 and row[0]==str(len(values)) and len(row[1])==16,'bounded_ordered_input')
            raw=bytes.fromhex(row[1]);value=struct.unpack('>d',raw)[0]
            support.need(math.isfinite(value) and raw.hex()==row[1],'canonical_finite_binary64')
            values.append(raw);digest.update(raw)
    support.need(len(values)==30001 and digest.hexdigest()==decoded,'every_prepared_input_bit')
    return values


def read_condition(study,condition,delivered,expected=None,*,fault=False):
    from Scripts.StructTrain.AxoneTimeLearner.framed_artifacts import FramedArtifactReader
    from p8_scientific_dense_reading import Events
    data=study.json(condition+'.json');record=data['trace']
    support.need(data['condition']==condition and data['samples']==30001 and record==study.named(condition+'.csv.qcf'),
        'declared_condition_trace')
    reader=FramedArtifactReader(study.root/record['path'],record);stream=csv.reader(reader.lines())
    support.need(next(stream,None)==HEADER,'all_fifteen_trace_columns')
    expected_file=None;other=itertools.repeat(None)
    if expected is not None:
        expected_file=expected.open(encoding='ascii',newline='');other=csv.reader(expected_file)
        support.need(next(other,None)==HEADER,'original_D1_leaf_header')
    events=[(Events(),Events()) for _ in SITES];ranges=[None if soma is None else dict(minimum=math.inf,maximum=-math.inf) for _,_,soma in SITES]
    digest=hashlib.sha256();expected_digest=hashlib.sha256();input_digest=hashlib.sha256()
    rows=0;differences=0;first=[];start=None;previous=None
    try:
        for cells in stream:
            support.need(rows<30001 and len(cells)==15,'complete_trace_row_shape')
            values=[float(v) for v in cells]
            support.need(all(math.isfinite(v) for v in values) and values[0]==rows,'finite_ordered_trace')
            if start is None:
                start=values[1];support.need(start==0.,'reset_clock_starts_at_zero')
            support.need(abs(values[1]-(start+rows/20000))<=1.e-12 and
                (previous is None or values[1]>previous),'complete_20kHz_clock')
            support.need(bits(values[2])==delivered[rows],'all_delivered_input_bits');input_digest.update(bits(values[2]))
            baseline=None
            if expected is not None:
                original=next(other,None);support.need(original is not None and len(original)==15,'complete_original_row')
                baseline=[float(v) for v in original]
            # One-memory-ULP fault is a reader control only. Never change a file.
            if fault:
                baseline=list(values)
                if rows==0:values[3]=math.nextafter(values[3],math.inf)
            for col,v in enumerate(values):
                actual=bits(v);digest.update(actual)
                if baseline is not None:
                    before=bits(baseline[col]);expected_digest.update(before)
                    if before!=actual:
                        differences+=1
                        if len(first)<32:first.append(dict(tick=rows,column=col,expected_binary64=before.hex(),actual_binary64=actual.hex()))
            for n,(_,column,soma) in enumerate(SITES):
                events[n][0].observe(rows,values[column]);events[n][1].observe(rows,values[column+1])
                if soma is not None:
                    ranges[n]['minimum']=min(ranges[n]['minimum'],values[soma]);ranges[n]['maximum']=max(ranges[n]['maximum'],values[soma])
            previous=values[1];rows+=1
        support.need(rows==30001 and (expected is None or next(other,None) is None),'all_ticks_no_tail')
    finally:
        if expected_file is not None:expected_file.close()
    frame=reader.verification();study.accept_frame(record)
    support.need(data['delivered_input_binary64_sha256']==input_digest.hexdigest() and
        data['physical_profile_unchanged'] is data['only_declared_input_changed'] is True,'native_delivered_input_and_profile_declarations')
    if not fault:
        support.need(data['baseline_comparison_performed'] is (expected is not None) and
            data['compared_scalars']==(450015 if expected is not None else 0) and
            data['differing_binary64_scalars']==differences and data['first_differences']==first,
            'independent_comparison_matches_actual_native_result')
    sites=[]
    for (name,_,_),pair,limits in zip(SITES,events,ranges):
        incoming,outgoing=[ev.finish(rows) for ev in pair]
        sites.append(dict(path=name,input_events=incoming,output_events=outgoing,input_pulse_count=len(incoming),
            output_pulse_count=len(outgoing),pulse_count_changed=len(incoming)!=len(outgoing),
            soma_sum_potential_range=limits,any_right_censored=any(e['right_censored'] for e in incoming+outgoing)))
    return dict(complete=True,condition=condition,samples=rows,scalars=rows*15,begin=start,end=previous,
        binary64_sha256=digest.hexdigest(),original_binary64_sha256=expected_digest.hexdigest() if expected is not None else None,
        delivered_input_binary64_sha256=input_digest.hexdigest(),baseline_comparison_performed=expected is not None,
        differing_binary64_scalars=differences,first_differences=first,sites=sites,framed_verification=frame,
        explicit_in_memory_fault=fault,events_discarded=False,potential_units='arbitrary_model_units')


def worker():
    value=dict(complete=False,models_executed=False,Native_executed=False,new_claims_created=False,
        new_reservations_created=False,quantity_settled=False,causal_mechanism_established=False,full_P8_accepted=False)
    try:
        own,_=ctx.declaration();OUT.mkdir(exist_ok=False)
        source=C/'p8-peer760-source-01';controller=C/'p8-peer760-aqua3060-01'
        descriptor=support.read(source/'source.json')
        support.need(descriptor['root_commit']==P['scientific_source_root'] and descriptor['bin_commit']==P['scientific_source_bin'] and
            len(descriptor['files'])==5,'original760_source_identity')
        for row in descriptor['files']:
            support.need((source/row['name']).read_bytes()==ctx.blob(ctx.receiver,own['root_commit'],row['workspace_path']) and
                support.record(source/row['name'])=={k:row[k] for k in ('bytes','sha256')},'actual760_source_matches_published_Git')
        support.need((source/'protocol.json').read_bytes()==ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
            descriptor['policy_workspace_path']),'exact_published760_protocol')
        owner=support.read(controller/'owner.json');proof=support.read(controller/'verification.json')
        native=support.read(PRIMARY/'native-gate/process/result.json');identity=support.read(PRIMARY/'native-gate/process/owned-process.json')
        request=support.read(PRIMARY/'native-gate/process/request.json');gate=support.read(PRIMARY/'native-gate/result.json')
        support.need(support.natural(owner) and support.natural(native) and proof['complete'] is proof['first_claim_consumed'] is True and
            owner['process_times']['creation_filetime']==P['owner_creation_filetime'] and
            native['process_times']['creation_filetime']==identity['creation_filetime']==P['native_creation_filetime'] and
            native==proof['native_process'] and gate==proof['gate'] and identity['job_name']==request['job_name']==native['job_name'],
            'same_actual_closed_owned_D4')
        support.need(request['memory_bytes']==2*GIB and request['maximum_processes']==16 and request['maximum_wall_seconds']==3600 and
            proof['resource_report']['first_stop'] is None,'original_finite_D4_limits')
        from Scripts.StructTrain.TimeLearner.native_gate import audit_junit
        from Scripts.StructTrain.TimeLearner.process_runner import verify_runtime
        from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record
        support.need(gate['assertion_status']=='passed' and gate['validity']=='valid' and
            audit_junit(PRIMARY/'native-gate/native.xml',[ID],full_names=True)==gate['inventory'],'one_closed_D4_protocol_assertion')
        runtime=request['runtime'];verify_runtime(runtime)
        support.need(runtime['runtime_fingerprint']==P['runtime_fingerprint']==identity['runtime_fingerprint'] and
            source_closure(support.SDK)==runtime['source_closure'],'unchanged_qualified_runtime_and_SDK')
        mappings=support.read(PRIMARY/'native-gate/process/loaded-files.json')
        support.need(native['cooperative_capture']=='completed' and native['runtime_provenance']=='loaded_files_captured' and
            len(mappings)==native['observed_module_files'] and runtime['executable'] in mappings and
            all(file_record(Path(r['path']))==r for r in mappings),'all_actual_loaded_module_bytes')
        for name in ('limits-before-exec.json','limits-after.json'):
            limits=support.read(PRIMARY/'native-gate/process'/name)
            support.need(limits['flags']==8712 and limits['memory_bytes']==2*GIB and limits['maximum_processes']==16 and
                limits['peak_job_memory_bytes']<=2*GIB,'actual_kernel_limits')
        before,total=transport.inventory(PRIMARY,512*1024**2,10000);support.save(OUT/'original-primary-inventory.json',before)
        claim=support.read(PRIMARY/'first-native-claim.json')
        configuration=__import__('json').loads(ctx.blob(ctx.receiver/'Bin',own['bin_commit'],
            'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P8/conduction-diagnostics-v1/D4-span50-r01-hetero-leaf-inputs.json'))
        support.need(claim['physical_execution_sha256']==P['physical_execution_sha256'] and
            claim['physical_definition']==configuration['physical_definition'] and
            claim['producer_root']==descriptor['root_commit'] and claim['producer_bin']==descriptor['bin_commit'] and
            [{k:r[k] for k in ('name','bytes','sha256')} for r in claim['private_inputs']]==
            [{k:r[k] for k in ('name','bytes','sha256')} for r in configuration['data_inputs']] and
            support.record(proof['first_claim']['path'])==support.record(PRIMARY/'first-native-claim.json')==
            {k:proof['first_claim'][k] for k in ('bytes','sha256')},'immutable_single_consumed_D4_claim')
        for row in claim['private_inputs']:
            support.need(support.record(row['path'])=={k:row[k] for k in ('bytes','sha256')},'unchanged_actual_input_file')
        context=C/'p8-reader607-context-frozen-01';context_proof=support.read(context/'verification.json')
        support.need(support.record(context/'verification.json')==P['context_proof'] and
            support.record(context/'owner.json')==P['context_owner'] and context_proof['complete'] is True and
            support.natural(support.read(context/'owner.json')),'qualified607_context')
        import p8_cohort_independent_reading as loader
        loader.load_reader_context(context/'modules',context_proof['records'])
        from p8_scientific_artifact_reading import Study
        study=Study(PRIMARY/'native-gate/native/P8ConductionLeafReplayDiagnostic');s=study.summary
        support.need(s['kind']=='axone_p8_detached_leaf_replay' and s['schema_version']==1 and s['complete'] is True and
            s['models_executed'] is True and all(s[k] is False for k in ('Train_executed','Cal_executed','Test_executed',
                'source_packet_reconstructed_from_events','causal_mechanism_established','full_P8_accepted')),'finite_complete_D4_not_training')
        prepared=support.read(PREP/'prepared-inputs.json')
        support.need(support.record(PREP/'prepared-inputs.json')==P['prepared_record'] and
            study.json('prepared-inputs.json')==prepared and study.json('original-case.json')==support.read(PREP/'original-case.json') and
            study.json('original-initial-fingerprints.json')==support.read(PREP/'original-initial-fingerprints.json'),
            'same_original_case_fingerprints_and_preparation')
        delivered=[inputs(Path(r['record']['path']),r['record'],r['decoded_binary64_sha256']) for r in prepared['inputs']]
        expected=Path(prepared['expected_leaf_trace']['path'])
        support.need(support.record(expected)=={k:prepared['expected_leaf_trace'][k] for k in ('bytes','sha256')},'exact_original_A_leaf_trace')
        a=read_condition(study,'A',delivered[0],expected);equivalent=a['differing_binary64_scalars']==0
        support.need(s['baseline_A_equivalent'] is equivalent and s['B_executed'] is equivalent and
            s['two_condition_comparison_interpretable'] is equivalent,'conditional_B_follows_full_A_result')
        fault=read_condition(study,'A',delivered[0],expected,fault=True)
        support.need(fault['differing_binary64_scalars']==1 and
            fault['first_differences'][0]['tick']==0 and fault['first_differences'][0]['column']==3,'single_ULP_reader_control_detected')
        conditions=[a]
        if equivalent:conditions.append(read_condition(study,'B',delivered[1]))
        else:support.need(s['reason']=='A_baseline_mismatch_B_not_started' and
            not any(n.startswith('B.') for n in study.records),'negative_A_retained_B_absent')
        support.save(OUT/'leaf-physical-profile.json',study.json('leaf-physical-profile.json'))
        detail=dict(complete=True,baseline_A_equivalent=equivalent,B_executed=equivalent,conditions=conditions,
            single_ULP_fault=dict(detected=True,coordinate=[0,3],additional_differing_scalars=1,primary_modified=False),
            pulse_definition='contiguous_samples_strictly_above_0.5_model_units',events_discarded=False,
            full_input_waveforms_compared=True,causal_mechanism_established=False,
            waveform_difference_is_not_a_single_parameter_intervention=True,receiver_calculated=False,model_executed_by_reader=False,
            potential_units='arbitrary_model_units')
        support.save(OUT/'independent-reading.json',detail);support.save(OUT/'study-byte-reading.json',study.remaining_bytes())
        support.need(transport.inventory(PRIMARY,512*1024**2,10000)[0]==before and
            all(support.record(context/'modules'/n)==r for n,r in context_proof['records'].items()),'primary_and_context_unchanged')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            baseline_A_equivalent=equivalent,B_executed=equivalent,independent_reading=support.ref(OUT/'independent-reading.json'),
            all_primary_bytes_read=True,full_input_binary64_values_verified=60002,
            actual_executed_condition_scalars_read=len(conditions)*450015,original_primary_unchanged=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
