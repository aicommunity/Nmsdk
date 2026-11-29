"""Independently check all recorded tree/explicit signals and quiet-growth prefixes."""
from __future__ import annotations
import argparse
import copy
import csv
import hashlib
import importlib.util
import io
import json
import math
import os
from pathlib import Path
import socket
import struct
import sys
import traceback

def require(value,reason):
    if not value:raise RuntimeError(reason)
def read(path):return json.loads(path.read_bytes())
def sha(raw):return hashlib.sha256(raw).hexdigest()
def module(path,name):
    spec=importlib.util.spec_from_file_location(name,path);value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
def bits(a,b):return struct.pack('>d',a)==struct.pack('>d',b)
def scalar(node,key):
    parameter=node['parameters'][key];require(parameter['binding'] is False,'tree_physical_bound_parameter')
    value=parameter['data'];kind=value['type']
    if kind=='binary64':return struct.unpack('>d',bytes.fromhex(value['value']))[0]
    if kind in ('signed_integer','unsigned_integer'):return int(value['value'])
    if kind in ('boolean','utf8'):return value['value']
    raise RuntimeError('tree_physical_unexpected_parameter_type')

def pairs(topology):
    result=[]
    def add(name,binary):result.append(('tree_'+name,'explicit_'+name,binary))
    signals=(('input',True),('output',True),('membrane',False),('decision',False),('lt_output',True),('inertial',False),('lt_input',False))
    for s in topology['sections']:
        name=s['id'];add(name+'_input',True);add(name+'_output',True)
        for i in range(1,s['segments']+1):
            for suffix,binary in signals:add(f'{name}_node{i}_{suffix}',binary)
        if s['carrier']=='NAxoneChainAndDelay':
            for i in range(1,s['segments']):add(f'{name}_delay{i}_input',True);add(f'{name}_delay{i}_output',True)
    for port in sorted(topology['ports']):add('port_'+port,True)
    add('main_output',True);return result

def physical(identity,condition,config,topology,canonical):
    require(identity['kind']=='semantic_model_identity' and identity['valid'] is True and identity['diagnostics']==[] and
            canonical(identity['model'])==identity['sha256'],'tree_physical_invalid_identity')
    world=identity['model'];nodes={n['path']:n for n in world['nodes']};sections=topology['sections'];frequency=condition['frequency_hz']
    require(len(nodes)==len(world['nodes']) and nodes['$']['child_order']==['Source','Tree',*['Explicit'+s['id'] for s in sections]],
            'tree_physical_root_order_or_node_inventory')
    require(nodes['$.Source']['class']=='NDatasetMatrix' and nodes['$.Source']['child_order']==['Generator1'] and
            nodes['$.Source.Generator1']['class']=='NPulseGeneratorTransit','tree_physical_ordinary_source_required')
    for key,value in (('NumSamples',1),('NumFeatures',1),('MaxSpikesPerFeature',4),('Delay',2.),('AdvanceSampleAfterBurst',False),('LoopSamples',False)):
        require(scalar(nodes['$.Source'],key)==value,'tree_physical_source_dataset_changed:'+key)
    for key,value in (('Amplitude',1.),('PulseLength',.001),('FrequencyDeviation',0.),('Delay',0.),('UseTransitSignal',False),('UsePatternOutput',False),('Frequency',0.)):
        require(scalar(nodes['$.Source.Generator1'],key)==value,'tree_physical_source_generator_changed:'+key)
    tree=nodes['$.Tree'];require(tree['class']=='NAxoneTreeChain' and tree['child_order']==[s['id'] for s in sections] and
        json.loads(scalar(tree,'Topology'))==topology,'tree_physical_declared_topology_changed')
    aliases={a['name']:a for a in tree['aliases']}
    require(len(aliases)==len(tree['aliases']) and set(aliases)==set(topology['ports']) and
        all(aliases[p]['component']==s and aliases[p]['property']=='Output' for p,s in topology['ports'].items()),'tree_physical_port_aliases_changed')
    mappings=[]
    for s in sections:
        mappings.extend([(f'$.Tree.{s["id"]}',f'$.Section_{s["id"]}'),('$.Explicit'+s['id'],f'$.Section_{s["id"]}')])
        for prefix in (f'$.Tree.{s["id"]}','$.Explicit'+s['id']):
            section=nodes[prefix];require(section['class']==s['carrier'],'tree_physical_carrier_changed')
            key='NumSegments' if s['carrier']=='NAxoneChain' else 'NumNodes'
            require(scalar(section,key)==s['segments'],'tree_physical_segment_count_changed')
            expected={prefix+'.Segment'+str(i) for i in range(1,s['segments']+1)}
            require({p for p in nodes if p.startswith(prefix+'.Segment') and '.' not in p[len(prefix)+1:]}==expected,
                'tree_physical_segment_inventory_changed')
            for i in range(1,s['segments']+1):
                path=prefix+'.Segment'+str(i);soma=nodes[path+'.Soma'];zone=nodes[path+'.LTZone']
                require(nodes[path]['class']=='NAxoneSegment' and soma['class']==scalar(section,'MembraneClassName') and
                    zone['class']==scalar(section,'LTZoneClassName'),'tree_physical_profile_images_changed')
                for channel in ('ExcChannel','InhChannel'):require(scalar(nodes[path+'.Soma.'+channel],'Capacity')==config['node_capacity_f'],
                    'tree_physical_node_capacity_changed')
                for name,value in (('TimeConstant',.00144),('Threshold',.02),('ThresholdOff',0.),('PulseAmplitude',1.),('UseLTZIntegtation',True),('UseSpikeStabilizer',True)):
                    require(scalar(zone,name)==value,'tree_physical_node_lt_changed:'+name)
            if s['carrier']=='NAxoneChainAndDelay':
                expected={prefix+'.Delay'+str(i) for i in range(1,s['segments'])}
                require({p for p in nodes if p.startswith(prefix+'.Delay') and '.' not in p[len(prefix)+1:]}==expected,'tree_physical_delay_inventory_changed')
                require(scalar(section,'InternodeDelayTime')==.002,'tree_physical_internode_recipe_changed')
                for i in range(1,s['segments']):
                    delay=nodes[prefix+'.Delay'+str(i)];expected_delay=condition['first_delay1_overrides_s'][s['id']] if i==1 else .002
                    require(delay['class']=='NAxoneDelay' and scalar(delay,'DelayTime')==expected_delay,'tree_physical_private_delay_changed')
    require(all(int(n['frequency_hz'])==frequency for n in nodes.values()),'tree_physical_multirate_graph')
    mappings.sort(key=lambda p:len(p[0]),reverse=True)
    def normalize(value):
        if isinstance(value,list):return [normalize(v) for v in value]
        if isinstance(value,dict):return {k:normalize(v) for k,v in value.items()}
        if isinstance(value,str):
            if value=='$.Tree:Input':return '$.Source.Generator1:Output'
            for old,new in mappings:
                if value==old or value.startswith(old+'.') or value.startswith(old+':'):return new+value[len(old):]
        return value
    def projection(side):
        selected=[n for n in nodes.values() if any(n['path']==(f'$.Tree.{s["id"]}' if side=='tree' else '$.Explicit'+s['id']) or
            n['path'].startswith((f'$.Tree.{s["id"]}' if side=='tree' else '$.Explicit'+s['id'])+'.') for s in sections)]
        return sorted([normalize(n) for n in selected],key=lambda n:n['path'])
    require(projection('tree')==projection('explicit'),'tree_physical_paired_parameters_or_children_differ')
    def projected_caches(side):
        prefixes=[f'$.Tree.{s["id"]}' if side=='tree' else '$.Explicit'+s['id'] for s in sections]
        selected=[c for c in world['caches'] if any(c['path']==p or c['path'].startswith(p+'.') for p in prefixes)]
        return sorted([normalize(c) for c in selected],key=lambda c:c['path'])
    require(projected_caches('tree')==projected_caches('explicit'),'tree_physical_paired_native_caches_differ')
    bindings=world['bindings']
    def incoming(target):return [b for b in bindings if b['target']==target]
    def link(target,source):require(incoming(target)==[{'kind':'property_pointer','source':source,'target':target,'slot':'0'}],
        'tree_physical_wrong_branch_or_source_binding')
    link('$.Tree:Input','$.Source.Generator1:Output')
    for s in sections:
        for side in ('tree','explicit'):
            target=(f'$.Tree.{s["id"]}' if side=='tree' else '$.Explicit'+s['id'])+':Input'
            parent=(f'$.Tree.{s["parent"]}' if side=='tree' else '$.Explicit'+s['parent'])
            source=(parent+'.Segment'+str(s['attach_segment'])+':Output' if s['parent'] else
                    '$.Tree:Input' if side=='tree' else '$.Source.Generator1:Output')
            link(target,source)
    def projected_bindings(side):
        prefixes=[f'$.Tree.{s["id"]}' if side=='tree' else '$.Explicit'+s['id'] for s in sections]
        selected=[b for b in bindings if any(b['target'].startswith(p+':') or b['target'].startswith(p+'.') for p in prefixes)]
        return sorted([normalize(b) for b in selected],key=lambda b:(b['target'],b['slot']))
    require(projected_bindings('tree')==projected_bindings('explicit'),'tree_physical_paired_internal_bindings_differ')
    return nodes

def signals(rows,observation,condition,topology,nodes):
    pair_list=pairs(topology);fields=['tick','time','source','tree_input',*[n for pair in pair_list for n in pair[:2]]]
    frequency=condition['frequency_hz'];binary=['source','tree_input',*[n for a,b,flag in pair_list if flag for n in (a,b)]]
    fronts={k:[] for k in binary};ends={k:[] for k in binary};high={k:False for k in binary}
    require(len(rows)==condition['samples_per_window'] and observation['complete'] is True and observation['failure']=='' and
        observation['samples']==len(rows) and observation['columns']==fields and observation['source_state_generation_begin']==2 and
        observation['all_paired_signals_binary64_equal'] is True and observation['nontrivial_section_terminals'] is True and
        observation['native_node_caches_match_membership'] is True and observation['model_unchanged'] is True,'tree_physical_incomplete_window')
    for tick,row in enumerate(rows):
        require(list(row)==fields and row['tick']==tick and all(math.isfinite(v) for v in row.values()) and
            abs(row['time']-tick/frequency)<=1e-12,'tree_physical_frame_schema_or_clock')
        require(bits(row['source'],row['tree_input']) and all(bits(row[a],row[b]) for a,b,_ in pair_list),'tree_physical_paired_bits_differ')
        for key in binary:
            require(row[key] in (0.,1.),'tree_physical_nonbinary_signal')
            now=row[key]==1.
            if now and not high[key]:fronts[key].append(tick)
            elif high[key] and not now:ends[key].append(tick)
            high[key]=now
        for s in topology['sections']:
            section=s['id'];input_name='tree_'+section+'_input'
            parent=('tree_'+s['parent']+'_node'+str(s['attach_segment'])+'_output') if s['parent'] else 'source'
            require(bits(row[input_name],row[parent]),'tree_physical_branch_stream_not_full')
            for i in range(1,s['segments']+1):
                previous=input_name if i==1 else f'tree_{section}_node{i-1}_output' if s['carrier']=='NAxoneChain' else f'tree_{section}_delay{i-1}_output'
                require(bits(row[f'tree_{section}_node{i}_input'],row[previous]),'tree_physical_node_input_binding_not_actual')
            require(bits(row['tree_'+section+'_output'],row[f'tree_{section}_node{s["segments"]}_output']),'tree_physical_terminal_not_last_node')
            if s['carrier']=='NAxoneChainAndDelay':
                for i in range(1,s['segments']):
                    label=f'tree_{section}_delay{i}';steps=int(scalar(nodes[f'$.Tree.{section}.Delay{i}'],'DelayTime')*frequency)
                    require(bits(row[label+'_input'],row[f'tree_{section}_node{i}_output']) and
                        bits(row[label+'_output'],0. if tick<steps else rows[tick-steps][label+'_input']),'tree_physical_fifo_not_actual_delay')
        for port,section in topology['ports'].items():require(bits(row['tree_port_'+port],row['tree_'+section+'_output']),'tree_physical_port_not_section_output')
        require(bits(row['tree_main_output'],row['tree_port_'+topology['output_port']]),'tree_physical_main_port_mismatch')
    require(not any(high.values()) and len(fronts['source'])==4 and
        observation['source_times']==[rows[t]['time'] for t in fronts['source']] and
        observation['front_counts']=={k:len(v) for k,v in fronts.items()} and
        all(fronts['tree_'+s['id']+'_output'] for s in topology['sections']),'tree_physical_source_history_or_silent_equality')
    planned=0.
    for index,(start,end) in enumerate(zip(fronts['source'],ends['source'])):
        planned+=condition['source_isi_s'][index]
        require(-1e-12<=rows[start]['time']-planned<=1/frequency+1e-12 and
            abs((end-start)/frequency-.001)<=2/frequency,'tree_physical_source_schedule_changed')
    return {'samples':len(rows),'source_times':observation['source_times'],'front_counts':observation['front_counts'],
            'paired_trace_columns':len(pair_list)*2,'all_paired_bits_equal':True}

def prefix(before,after):
    excluded={'tree_Left_output','explicit_Left_output','tree_main_output','explicit_main_output',
              'tree_port_left','explicit_port_left','tree_port_main','explicit_port_main'}
    fields=[n for n in before[0] if n not in excluded]
    require(len(before)==len(after) and all(n in after[0] for n in fields),'tree_physical_growth_prefix_inventory')
    require(all(bits(row[n],after[tick][n]) for tick,row in enumerate(before) for n in fields),'tree_physical_old_prefix_changed')
    return len(fields)

def growth_parameters(before,after):
    old={n['path']:n for n in before['model']['nodes']};new={n['path']:n for n in after['model']['nodes']}
    for name,node in old.items():
        require(name in new,'tree_physical_growth_removed_node')
        left=copy.deepcopy(node);right=copy.deepcopy(new[name])
        if name=='$.Tree':left['parameters'].pop('Topology');right['parameters'].pop('Topology')
        if name in ('$.Tree.Left','$.ExplicitLeft'):
            key='NumSegments' if node['class']=='NAxoneChain' else 'NumNodes'
            left['parameters'].pop(key);right['parameters'].pop(key);left.pop('child_order');right.pop('child_order')
        require(left==right,'tree_physical_growth_modified_old_parameters')
    old_cache={c['path']:c for c in before['model']['caches']};new_cache={c['path']:c for c in after['model']['caches']}
    require(all(p in new_cache and value==new_cache[p] for p,value in old_cache.items()),'tree_physical_growth_changed_old_native_cache')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('data-root','gate-pointer','archive-adapter','gate-helper','output'):p.add_argument('--'+name,type=Path,required=True)
    for name in ('archive-id','archive-adapter-sha256','gate-helper-sha256'):p.add_argument('--'+name,required=True)
    args=p.parse_args();sys.dont_write_bytecode=True
    require(os.name=='nt' and socket.gethostname().upper()=='AQUA3060','server15_required')
    require(sha(args.archive_adapter.read_bytes())==args.archive_adapter_sha256 and sha(args.gate_helper.read_bytes())==args.gate_helper_sha256,'tree_physical_dependency_changed')
    adapter=module(args.archive_adapter,'tree_archive');helper=module(args.gate_helper,'tree_gate')
    data,_,_=adapter.root_identity(args.data_root,args.archive_id);output=args.output.resolve()
    require(output.is_relative_to(data/'Experiments') and not output.exists(),'fresh_tree_physical_audit_required');output.mkdir(parents=True)
    result={'kind':'axone_tree_physical_equivalence_analysis','schema_version':1,'analysis_complete':False,'model_executed':False,
            'scientific_verdict':None,'producer_sha256':sha(Path(__file__).read_bytes())}
    try:
        gate,contract,pointer=helper.native_gate(data,args.gate_pointer,16,adapter,args)
        require(contract['kind']=='axone_tree_physical_equivalence_contract','tree_physical_contract_changed')
        runtime=read(gate/'runtime.json');source=Path(runtime['windows_source_root']);sys.path.insert(0,str(source))
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        from Scripts.StructTrain.TimeLearner.model_identity import canonical_model_sha256 as canonical
        require(source_closure(source)==runtime['source_closure'],'tree_physical_sdk_changed')
        for record in contract['source_records']:
            raw=(source/record['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
            require(len(raw)==record['canonical_lf_bytes'] and sha(raw)==record['canonical_lf_sha256'],'tree_physical_source_record_changed')
        payload=module(source/'Scripts/StructTrain/AxoneTimeLearner/Analyze-Server15CanonicalStudy.py','tree_payload').payload
        config_raw=(source/contract['condition_workspace_path']).read_bytes();config=json.loads(config_raw);checked=[];controls=[];samples=0
        for condition in config['cases']:
            folder=gate/'native-gate/native/AxoneTreePhysicalStudy'/condition['id'];study=read(folder/'study.json')
            require(study['kind']=='axone_tree_physical_equivalence_study' and study['schema_version']==1 and study['complete'] is True and
                study['id']==condition['id'] and study['growth'] is condition['grow_left'] and study['frequency_hz']==condition['frequency_hz'] and
                study['span_ms']==condition['span_ms'] and study['topology_kind']==condition['topology_kind'] and
                study['training_performed'] is False and study['classification_evaluated'] is False and study['logger_system_mask']==4294967291,
                'tree_physical_native_scope_changed')
            phases=['before','after'] if condition['grow_left'] else ['before'];records={r['path']:r for r in study['artifacts']}
            expected={'condition.json',*[phase+suffix for phase in phases for suffix in ('.csv.zlib','-model.json.zlib','-model-after.json.zlib','-observation.json.zlib')]}
            require(len(records)==len(study['artifacts']) and set(records)==expected and {f.name for f in folder.iterdir()}=={'study.json',*expected},'tree_physical_primary_inventory')
            def raw(name):return payload(folder,records[name])
            require(raw('condition.json')==config_raw,'tree_physical_condition_changed')
            observations=[];old_rows=None;old_model=None
            for phase in phases:
                topology=condition['topology_after'] if phase=='after' else condition['topology_before']
                model=json.loads(raw(phase+'-model.json.zlib'));model_after=json.loads(raw(phase+'-model-after.json.zlib'))
                require(model==model_after,'tree_physical_actual_model_changed')
                nodes=physical(model,condition,config,topology,canonical)
                observation=json.loads(raw(phase+'-observation.json.zlib'));csv_raw=raw(phase+'.csv.zlib')
                reader=csv.DictReader(io.StringIO(csv_raw.decode(),newline=''));rows=[{k:float(v) for k,v in row.items()} for row in reader]
                require(reader.fieldnames==observation['columns'] and observation['phase']==phase,'tree_physical_csv_header_or_phase')
                summary=signals(rows,observation,condition,topology,nodes);summary.update(phase=phase,primary_csv_sha256=sha(csv_raw),model_sha256=model['sha256'])
                observations.append(summary);samples+=len(rows)
                if not controls:
                    bad=list(rows);bad[7]=dict(bad[7]);key='tree_Root_node1_membrane';bad[7][key]=math.nextafter(bad[7][key],math.inf)
                    mutations=[('changed_analog_sample',lambda:signals(bad,observation,condition,topology,nodes))]
                    wrong=copy.deepcopy(observation);wrong['source_times'][0]+=1/condition['frequency_hz']
                    mutations.append(('false_source_history',lambda:signals(rows,wrong,condition,topology,nodes)))
                    wrong_model=copy.deepcopy(model);next(b for b in wrong_model['model']['bindings'] if b['target']=='$.Tree.Left:Input')['source']='$.Tree.Root.Segment2:Output'
                    wrong_model['sha256']=canonical(wrong_model['model'])
                    mutations.append(('resigned_wrong_branch_tap',lambda:physical(wrong_model,condition,config,topology,canonical)))
                    for name,change in mutations:
                        try:change()
                        except RuntimeError as error:controls.append({'name':name,'rejected':True,'reason':str(error)})
                        else:raise RuntimeError('tree_physical_mutation_not_rejected:'+name)
                if phase=='after':
                    growth_parameters(old_model,model);count=prefix(old_rows,rows)
                    require(study['old_nodes_and_port_endpoints_preserved'] is True and study['unchanged_prefix_trace_columns']==count,'tree_physical_growth_claim_changed')
                    summary['unchanged_prefix_trace_columns']=count
                else:old_rows,old_model=rows,model
            require(study['windows']==[json.loads(raw(phase+'-observation.json.zlib')) for phase in phases],'tree_physical_window_index_changed')
            checked.append({'id':condition['id'],'growth':condition['grow_left'],'windows':observations})
        require(len(checked)==16 and sum(len(c['windows']) for c in checked)==20 and samples==900020 and
            source_closure(source)==runtime['source_closure'],'tree_physical_incomplete_total_or_sdk_changed')
        result.update(analysis_complete=True,input_manifest_sha256=pointer['manifest']['sha256'],cases=checked,mutation_controls=controls,
            actual_windows=20,actual_samples=samples,scope='Composition equality and quiet growth with ordinary full M4 source; no new training, classification, continuous-growth or physiological validity claim.')
    except BaseException as error:result.update(error=str(error),traceback=traceback.format_exc())
    with (output/'result.json').open('x',encoding='utf-8',newline='\n') as stream:json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'analysis_complete':result['analysis_complete'],'error':result.get('error')}));return 0 if result['analysis_complete'] else 1
if __name__=='__main__':raise SystemExit(main())
