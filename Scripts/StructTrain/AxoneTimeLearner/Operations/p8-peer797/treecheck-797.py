"""Test the fixed 794 rule on full original managed Train targets and fixed delays."""
from contextlib import redirect_stdout
import csv
import json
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
OWN=C/'p8-peer797-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_peer_closed_transport as transport
import p8_leaf_replay_archive as contract
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_saved_Train_treecheck797' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','compiler_allowed','new_claims_allowed','new_reservations_allowed',
        'parameter_tuning_allowed')),'saved_stream_only797')
ctx=support.PeerControl(797,Path(__file__),P,source_files=11)
OUT=D/'Reviews/p8-train797-treecheck-reading-01';ARCHIVE=D/'NativeChecks'/contract.ATTEMPT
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


def qualify_channels(profile):
    nodes={n['path']:n for n in profile['nodes']}
    for i in range(1,4):
        base='$.Segment'+str(i)
        def check(name,kind,**props):
            node=nodes[base+'.'+name]
            support.need(node['class']==kind and scalar(node,'Activity','boolean') and
                scalar(node,'TimeStep','unsigned_integer')==20000 and node['frequency_hz']=='20000','active_channel_class')
            for k,v in props.items():
                support.need(scalar(node,k,'boolean' if type(v) is bool else 'binary64')==v,'fixed_'+name+k)
        check('Inertial','NAperiodicLink',Bias=-1.,Tau=.001)
        check('PosGenerator','NPNeuronPosCGenerator',Amplitude=1.)
        check('Soma','NPMembraneBio',FeedbackGain=2.,ResetAvailable=True)
        expected=[('LTZone:Output','Soma:InputFeedbackSignal')]
        for sign,t,source in [('Exc',-1.,'Inertial'),('Inh',1.,'PosGenerator')]:
            channel='Soma.'+sign+'Channel'
            syn='Soma.'+sign+'Synapse1'
            check(channel,'NP'+sign+'ChannelBio',Type=t,Capacity=2.5e-11,Resistance=1e7,
                  RestingResistance=1e7,FBResistance=1e7,UseAveragePotential=True,UseAverageSynapsis=False)
            check(syn,'NPSynapseBio',UsePulseSignal=True,UsePresynapticInhibition=False)
            expected.extend([(source+':Output',channel+':ChannelInputs'),(syn+':Output',channel+':SynapticInputs')])
        actual=[(r['source'],r['target']) for r in profile['bindings'] if r['target'].startswith(base+'.Soma')]
        support.need(sorted(actual)==sorted((base+'.'+s,base+'.'+t) for s,t in expected),'all_soma_links')


def pulses(stream):
    support.need(stream[0]==stream[-1]==0. and set(stream)<={0.,1.},'complete_binary_train')
    starts=[i for i,x in enumerate(stream) if x and not stream[i-1]]
    ends=[i for i,x in enumerate(stream) if not x and stream[i-1]]
    support.need(len(starts)==len(ends) and all(t<u for t,u in zip(starts,ends)),'paired_edges')
    return [[t,u] for t,u in zip(starts,ends)]


def segment(xs,r,probe):
    # The forecast uses only xs and previously calculated states.
    z=p=prev=older=0.
    exc,inh=-1.,1.
    ys=[];ms=[];active=[]
    for tick,x in enumerate(xs):
        fb=2.*older
        fast=probe and x==0. and fb>0.
        active.append(float(fast))
        z+=(x-z)/(5. if fast else 20.)
        exc+=(((z-1.)-fb)-exc)/5.
        inh+=((1.-fb)-inh)/5.
        m=exc+inh
        p,y=step(p,prev,m,r)
        support.need(math.isfinite(p) and math.isfinite(m),'finite_closed_state')
        older,prev=prev,y
        ys.append(y);ms.append(m)
    return ys,ms,dict(segment=r['segment'],inputs=pulses(xs),outputs=pulses(ys),accelerated=pulses(active))


def grid(model,ref,case,window):
    nodes={n['path']:n for n in model['nodes']}
    caches={n['path']:n for n in model['caches']}
    need=support.need
    leaves=['Leaf'+str(i) for i in range(1,5)]
    need(len(nodes)==len(caches)==131 and model['schema_version']==2 and
         nodes['$']['class']=='NAxoneTreeChain' and nodes['$']['child_order']==['Stem']+leaves and
         nodes['$.Stem']['class']=='NAxoneChain' and nodes['$.Stem']['child_order']==['Segment1'] and
         [(a['name'],a['component'],a['property']) for a in nodes['$']['aliases']]==
         [('p'+str(i),l,'Output') for i,l in enumerate(leaves,1)],'tree_layout')
    need(all(scalar(n,'Activity','boolean') and scalar(n,'TimeStep','unsigned_integer')==20000 and
             n['frequency_hz']=='20000' for n in nodes.values()),'tree_clock')
    links=[dict(kind='stimulus_port',slot='0',source='source',target='$:Input')]
    segments=['$.Stem.Segment1']
    grids=[]
    def link(x,y):
        links.append(dict(kind='property_pointer',slot='0',source=x+':Output',target=y+':Input'))
    for i,leaf in enumerate(leaves):
        base='$.'+leaf
        need(nodes[base]['class']=='NAxoneChainAndDelay' and nodes[base]['child_order']==
             ['Segment1','Delay1','Segment2','Delay2','Segment3'],'leaf_order')
        link('$.Stem.Segment1',base)
        segments.extend(base+'.Segment'+str(k) for k in (1,2,3))
        times=[]
        for j in (1,2):
            key=base+'.Delay'+str(j)
            link(base+'.Segment'+str(j),key)
            link(key,base+'.Segment'+str(j+1))
            delay=scalar(nodes[key],'DelayTime','binary64')
            n=math.floor(delay*20000.)
            need(nodes[key]['class']=='NAxoneDelay' and n==(case['delays'][i]['final_tick'] if window and j==1 else 40),
                 'actual_delay_steps')
            times.append(n)
        grids.append(times)
    for base in segments:
        def remap(row):
            return json.loads(json.dumps(row).replace('$.Segment1',base))
        for key,index in [('nodes',nodes),('caches',caches)]:
            parts=[remap(v) for v in ref[key] if v['path'].startswith('$.Segment1')]
            need(len(parts)==9 and all(index[v['path']]==v for v in parts),'same_segment_'+key+base)
        links.extend(remap(v) for v in ref['bindings'] if v['target'].startswith('$.Segment1.'))
    canon=lambda items:sorted(json.dumps(v,sort_keys=True) for v in items)
    need(canon(links)==canon(model['bindings']),'all_tree_links')
    return grids


def load_train(case,window,pins,used,profile):
    import zlib
    from Scripts.StructTrain.AxoneTimeLearner.framed_artifacts import FramedArtifactReader
    need=support.need
    root=D/'NativeChecks'/case['attempt_id']/'native-gate/native/P8ScientificTrainCal'
    def read(name):
        path=root/name
        need(path.stat().st_size<=16*support.MIB and support.record(path)==pins[str(path)],'exact_770_'+name)
        used[str(path)]=pins[str(path)]
        return path.read_bytes()
    study=json.loads(read('study.json'))
    name='train'+str(window)
    def artifact(suffix):
        [row]=[v for v in study['artifacts'] if v['path']==name+suffix]
        return row
    rec=artifact('.json.zlib')
    raw=read(rec['path']);size=rec['raw_bytes']
    need(rec['encoding']=='qt-qcompress-zlib-v1' and 0<size<=16*support.MIB and int.from_bytes(raw[:4],'big')==size
        and hashlib.sha256(raw).hexdigest()==rec['stored_sha256'],'compressed_window')
    dec=zlib.decompressobj();plain=dec.decompress(raw[4:],size+1)
    need(dec.eof and not dec.unused_data and not dec.unconsumed_tail and len(plain)==size and
         hashlib.sha256(plain).hexdigest()==rec['raw_sha256'],'window_digest')
    trial=json.loads(plain)
    ident=trial['tree_model_identity']
    need(window or ident['sha256']==P['initial_tree'],'actual_initial_tree')
    delays=grid(ident['model'],profile,case,window)
    rec=artifact('.csv.qcf')
    need(trial['receiver_id']=='R01' and trial['traces']==dict(samples=30001,dense=rec),'one_receiver')
    qcf=root/rec['path']
    pin=dict(bytes=rec['stored_bytes'],sha256=rec['stored_sha256'])
    need(support.record(qcf)==pin,'qcf_pin')
    used[str(qcf)]=pin
    rows=csv.reader(FramedArtifactReader(qcf,rec).lines())
    header=['tick','time','source']+['R01_terminal'+str(i) for i in range(4)]+['R01_soma'+str(i) for i in range(4)]
    need(next(rows)==header+['R01_lt_input','R01_output','R01_lt_output','R01_lt_potential'],'dense_header')
    streams=[[] for _ in range(5)]
    for tick,row in enumerate(rows):
        v=list(map(float,row))
        if tick==0:start=v[1]
        need(len(v)==15 and all(map(math.isfinite,v)) and tick==v[0] and tick<30001 and
             abs(v[1]-start-tick/20000.)<1e-8,'clock_and_frame')
        for col,x in zip(streams,v[2:7]):col.append(x)
    need(len(streams[0])==30001 and pulses(streams[0])==
         [[t,t+20] for t in case['source_targets'][0]['expected_source_ticks']] and
         [len(pulses(s)) for s in streams[1:]]==case['terminal_packet_counts'][window],'preserved_inputs_and_counts')
    return streams,delays,ident['sha256']


def propagate(xs,params,delays,local):
    stem,_,root=segment(xs,dict(params[0],segment='Stem.Segment1'),local)
    summaries=[root];terminal=[]
    for i,grid in enumerate(delays,1):
        signal=stem
        for j,param in enumerate(params,1):
            signal,_,info=segment(signal,dict(param,segment=f'Leaf{i}.Segment{j}'),local)
            summaries.append(info)
            if j<3:
                n=grid[j-1]
                support.need(not any(signal[-n:]),'no_censoring')
                signal=[0.]*n+signal[:-n]
        terminal.append(signal)
    for rec in summaries:
        inp=rec['inputs'];out=rec['outputs']
        rec['one_front_per_input_interval']=(len(inp)==len(out)==4 and
            all(l<=a<h for (l,h),(a,b) in zip(inp,out)))
    ends=[pulses(s) for s in terminal]
    aligned=[path[i][0] for i,path in enumerate(ends)] if all(len(x)==4 for x in ends) else None
    return terminal,dict(segments=summaries,terminal_intervals=ends,diagonal_ticks=aligned,
        diagonal_spread_ticks=max(aligned)-min(aligned) if aligned else None,
        four_at_every_segment=all(len(s['outputs'])==4 for s in summaries))


def investigate(profile,parameters):
    need=support.need
    base=D/'Reviews/p8-bounded770-five-span-synthesis-01'
    manifest=base/'manifest.json'
    need(support.record(manifest)==P['manifest770'],'manifest770')
    files=support.read(manifest)['files']
    used={str(manifest):P['manifest770']}
    for name in ('Results.json','source-manifest.json'):
        need(support.record(base/name)==files[name],'verified_770')
        used[str(base/name)]=files[name]
    cases=support.read(base/'Results.json')['managed']
    pins=support.read(base/'source-manifest.json')['selected_server_files']
    need([c['span_ms'] for c in cases]==[25,50,100,200,480] and P['filter_denominators']==[20,5] and
        P['accelerated_when']=='x_zero_and_local_feedback_positive' and P['scope']=='all_13_segments_train_only','finite_scope')
    pending=[];results=[]
    for case in cases:
        for window in ([0] if case['span_ms']==50 else [0,13]):
            streams,steps,tree=load_train(case,window,pins,used,profile)
            predicted,baseline=propagate(streams[0],parameters,steps,False)
            for i,signal in enumerate(predicted):
                need(len(signal)==30001 and all(bits(a)==bits(b) for a,b in zip(signal,streams[i+1])),
                    'terminal_bit_equality_'+str((case['span_ms'],window,i)))
            row=dict(span_ms=case['span_ms'],window=window,source=pulses(streams[0]),delays=steps,tree_sha256=tree,
                runtime=case['runtime_fingerprint'],attempt=case['attempt_id'],baseline=baseline,all_four_terminals_exact=True)
            pending.append((streams[0],row))
    need(len(pending)==9,'all_baselines_before_contrast')
    for xs,row in pending:
        _,local=propagate(xs,parameters,row['delays'],True)
        local['terminal_edge_shifts_ticks']=[[[a-c,b-d] for (a,b),(c,d) in zip(now,old)]
            for now,old in zip(local['terminal_intervals'],row['baseline']['terminal_intervals'])]
        row['local']=local
        results.append(row)
    need(all(support.record(Path(n))==ref for n,ref in used.items()),'all_train_evidence_unchanged')
    return results,used


def worker():
    value=dict(complete=False,native_models_executed=False,Native_executed=False,new_claims_created=False,new_reservations_created=False,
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
        sealer=support.load('recovery797_sealer',OWN/'Seal-Server15Attempt.py')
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
        pulse=C.parent/'nmsdk-axone-sdks/686dbaf1/Libraries/Nmsdk-PulseLib'
        revision=P['source_code_records'][0]['revision']
        for name,expected in P['channel_blobs'].items():
            blob=ctx.blob(pulse,revision,name)
            support.need(hashlib.sha1(b'blob '+str(len(blob)).encode()+b'\0'+blob).hexdigest()==expected,'immutable_channel_blob')
        qualify_channels(profile)
        support.save(OUT/'qualified-parameters.json',dict(complete=True,parameters=parameters,sources=sources,
            constructor_header_sha256=hashlib.sha256(header).hexdigest(),physical_profile_sha256=study.named('leaf-physical-profile.json')['raw_sha256'],
            membrane_sum_is_LT_neural_input=True,qualified_channel_order=True,initial_potential_and_output_from_Reset=True,
            existing_default_synapse_children_do_not_establish_a_synaptic_cause=True))
        cases,used=investigate(profile,parameters)
        result=dict(complete=True,conditions=cases,measured_channel_states=False,
            candidate_zero_synaptic_conductance=True,feedback_from_recorded_outputs=False,
            potential_units='arbitrary_model_units',parameter_tuning_performed=False,Native_executed=False,
            offline_counterfactual=True,uses_known_packet_end=False,
            compared_terminal_columns=4,samples_per_condition=30001,train_windows=9,verified_sources=used)
        support.save(OUT/'treecheck-reading.json',result);support.save(OUT/'study-byte-reading.json',study.remaining_bytes())
        with redirect_stdout(io.StringIO()):sealer.verify(args)
        support.need(transport.inventory(ARCHIVE,1024**3,10000)[0]==before and
            all(support.record(context/'modules'/n)==r for n,r in proof['records'].items()),'primary_and_context_unchanged')
        support.need(transport.inventory(OUT,P['maximum_output_bytes'],128)[1]<=P['maximum_output_bytes'],'finite_derived_output')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            reading=support.ref(OUT/'treecheck-reading.json'),parameters=support.ref(OUT/'qualified-parameters.json'),
            offline_counterfactual=True,closed_loop_baseline_verified=True,causal_intervention_performed=True,primary_unchanged=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
