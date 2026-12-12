"""Test a post-packet filter cut only after autonomous D4 chain reconstruction."""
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
OWN=C/'p8-peer793-source-01';sys.path.insert(0,str(OWN))
import p8_peer_control_support as support
import p8_peer_closed_transport as transport
import p8_leaf_replay_archive as contract
P=support.read(OWN/'protocol.json')
support.need(P['kind']=='axone_P8_saved_D4_tailprobe793' and P['node']=='AQUA3060' and
    all(P[k] is False for k in ('Native_allowed','models_allowed','compiler_allowed','new_claims_allowed','new_reservations_allowed',
        'parameter_tuning_allowed')),'saved_stream_only793')
ctx=support.PeerControl(793,Path(__file__),P,source_files=11)
OUT=D/'Reviews/p8-leaf793-tailprobe-reading-01';ARCHIVE=D/'NativeChecks'/contract.ATTEMPT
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


def delays(profile):
    nodes={n['path']:n for n in profile['nodes']}
    expected=[]
    for i,seconds in enumerate((.005,.002),1):
        key='$.Delay'+str(i)
        n=nodes[key]
        support.need(n['class']=='NAxoneDelay' and scalar(n,'Activity','boolean') and
            scalar(n,'TimeStep','unsigned_integer')==20000 and scalar(n,'DelayTime','binary64')==seconds,
            'exact_delay_grid')
        expected.extend([('$.Segment'+str(i)+':Output',key+':Input'),(key+':Output','$.Segment'+str(i+1)+':Input')])
    actual=[(r['source'],r['target']) for r in profile['bindings'] if
            r['source'].startswith('$.Delay') or r['target'].startswith('$.Delay')]
    support.need(sorted(actual)==sorted(expected),'exact_delay_links')
    return (100,40)


def read_condition(study,condition):
    from Scripts.StructTrain.AxoneTimeLearner.framed_artifacts import FramedArtifactReader
    record=study.json(condition+'.json')['trace']
    rows=csv.reader(FramedArtifactReader(study.root/record['path'],record).lines())
    support.need(next(rows,None)==HEADER,'D4_columns')
    columns=[[] for _ in HEADER]
    for tick,row in enumerate(rows):
        v=list(map(float,row))
        support.need(len(v)==15 and tick==v[0] and tick<30001 and all(map(math.isfinite,v)),'ordered_finite_frame')
        for col,x in zip(columns,v):col.append(x)
    support.need(len(columns[0])==30001,'full_trace')
    return columns


def pulses(stream):
    support.need(stream[0]==stream[-1]==0. and set(stream)<={0.,1.},'complete_binary_train')
    starts=[i for i,x in enumerate(stream) if x and not stream[i-1]]
    ends=[i for i,x in enumerate(stream) if not x and stream[i-1]]
    support.need(len(starts)==len(ends) and all(t<u for t,u in zip(starts,ends)),'paired_edges')
    return [[t,u] for t,u in zip(starts,ends)]


def segment(xs,r,probe):
    # The forecast uses only xs and previously calculated states.
    events=pulses(xs)
    boundary=events[-1][1] if events else None
    z=p=prev=older=0.
    exc,inh=-1.,1.
    ys=[];ms=[];cuts=[]
    for tick,x in enumerate(xs):
        fb=2.*older
        if probe and tick==boundary:
            cuts.append(dict(tick=tick,filter_before=z,exc_before=exc,inh_before=inh,
                             LT_before=p,previous_y=prev,older_y=older))
            z=0.
        z+=(x-z)/20.
        exc+=(((z-1.)-fb)-exc)/5.
        inh+=((1.-fb)-inh)/5.
        m=exc+inh
        p,y=step(p,prev,m,r)
        support.need(math.isfinite(p) and math.isfinite(m),'finite_closed_state')
        older,prev=prev,y
        ys.append(y);ms.append(m)
    return ys,ms,dict(segment=r['segment'],inputs=events,outputs=pulses(ys),cuts=cuts)


def chain(xs,parameters,grid,sites):
    channels={};summary=[]
    for i,r in enumerate(parameters):
        ys,ms,row=segment(xs,r,i+1 in sites)
        summary.append(row)
        k=2+i*5
        channels.update({k:xs,k+1:ys,k+2:ms})
        if i<2:
            delay=grid[i]
            support.need(not any(ys[-delay:]),'no_delayed_output_censored')
            xs=[0.]*delay+ys[:-delay]
            channels.update({k+3:ys,k+4:xs})
    return channels,summary


def compare(before,after):
    support.need(set(before)==set(after)==set(range(2,15)),'all_channels')
    result={}
    for k in before:
        a,b=before[k],after[k]
        support.need(len(a)==len(b)==30001,'all_ticks')
        diffs=[i for i,(x,y) in enumerate(zip(a,b)) if bits(x)!=bits(y)]
        result[HEADER[k]]=dict(count=len(diffs),first=diffs[0] if diffs else None)
    return result


def investigate(study,parameters,grid):
    support.need(P['first_extra_sites']=={'A':1,'B':2} and P['cut']=='last_falling_edge_only'
                 and P['secondary']=='only_if_extra_persists_downstream','fixed_intervention')
    base={};report={}
    for condition,site in P['first_extra_sites'].items():
        cols=read_condition(study,condition)
        original={k:cols[k] for k in range(2,15)}
        computed,summary=chain(cols[2],parameters,grid,())
        check=compare(original,computed)
        support.need(all(v['count']==0 for v in check.values()),'autonomous_baseline_'+condition+str(check))
        support.need(len(summary[site-1]['inputs'])==4 and len(summary[site-1]['outputs'])==5 and
            all(len(row['outputs'])==4 for row in summary[:site-1]),'exact_first_extra_site')
        base[condition]=computed
        report[condition]=dict(baseline=summary,bitwise_baseline=check)
    for condition,site in P['first_extra_sites'].items():
        def trial(sites):
            changed,stats=chain(base[condition][2],parameters,grid,sites)
            diff=compare(base[condition],changed)
            cut=stats[site-1]['cuts'][0]['tick']
            support.need(all(v['first'] is None or v['first']>=cut for v in diff.values())
                         and diff[HEADER[2]]['count']==0 and diff[HEADER[4+5*(site-1)]]['first']==cut,
                         'same_boundary_and_causal_prefix')
            return dict(sites=sites,segments=stats,differences=diff)
        primary=trial([site])
        report[condition]['single_site']=primary
        rows=primary['segments']
        if len(rows[site-1]['outputs'])==4 and len(rows[-1]['outputs'])>4:
            report[condition]['propagated_probe']=trial(list(range(site,4)))
    return report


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
        sealer=support.load('recovery793_sealer',OWN/'Seal-Server15Attempt.py')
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
        cases=investigate(study,parameters,delays(profile))
        result=dict(complete=True,conditions=cases,measured_channel_states=False,
            candidate_zero_synaptic_conductance=True,feedback_from_recorded_outputs=False,
            potential_units='arbitrary_model_units',parameter_tuning_performed=False,Native_executed=False,
            offline_counterfactual=True,uses_known_packet_end=True,
            compared_signal_columns=13,samples_per_condition=30001,dense_scalars_read=900030)
        support.save(OUT/'tailprobe-reading.json',result);support.save(OUT/'study-byte-reading.json',study.remaining_bytes())
        with redirect_stdout(io.StringIO()):sealer.verify(args)
        support.need(transport.inventory(ARCHIVE,1024**3,10000)[0]==before and
            all(support.record(context/'modules'/n)==r for n,r in proof['records'].items()),'primary_and_context_unchanged')
        support.need(transport.inventory(OUT,P['maximum_output_bytes'],128)[1]<=P['maximum_output_bytes'],'finite_derived_output')
        value.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],
            reading=support.ref(OUT/'tailprobe-reading.json'),parameters=support.ref(OUT/'qualified-parameters.json'),
            offline_counterfactual=True,closed_loop_baseline_verified=True,causal_intervention_performed=True,primary_unchanged=True)
    except Exception:value['error']=traceback.format_exc()
    value['finished']=True;support.save(ctx.out/'verification.json',value)
    if OUT.is_dir():support.save(OUT/'verification.json',value)
    return 0 if value['complete'] else 1
if __name__=='__main__':raise SystemExit(worker() if sys.argv[1:]==['--worker'] else ctx.run())
