"""Independent artifact reader; caller must resolve native/P5/P8 provenance."""
from __future__ import annotations
from copy import deepcopy
import json
import struct
import arbor_transfer_audit as single
import trained_arbor_growth as design

canonical=single.canonical

def need(value,reason):
    if not value:raise ValueError('arbor_growth_audit_'+reason)

def schedule():
    result=[('initial','initial_host',1),('checkpoint1','cold_private_checkpoint',1)]
    for n in range(2,17):
        result.extend([(f'attach{n}-rollback','physical_rollback_replay',n-1),(f'attach{n}','after_attachment',n)])
        if n in (2,4,8,16):result.append((f'checkpoint{n}','cold_private_checkpoint',n))
    return result

def index(rows):
    need(len(rows)==36,'whole_window_inventory')
    for row,(name,purpose,count) in zip(rows,schedule()):
        need(row['id']==name and row['purpose']==purpose and row['receiver_count']==count and row['samples']==30001,
            'ordered_window_inventory')
        need([r['id'] for r in row['traces']]==[f'r{i}' for i in range(1,count+1)],'complete_ordered_receiver_inventory')

def topology(archive):
    b=archive['bindings'];nodes=archive['graph']['identity']['model']['nodes']
    tree=next(n for n in nodes if n['path']=='$.'+b['tree'])
    value=tree['parameters']['Topology'];need(value['binding'] is False and value['data']['type']=='utf8','topology_parameter')
    return json.loads(value['data']['value'])

def subtree(archive,root,boundaries=None,omit_root_input=False):
    """Reconstruct native semantic identity, including caches and port roles."""
    model=archive['graph']['identity']['model'];boundaries=boundaries or {}
    nodes=[deepcopy(n) for n in model['nodes'] if n['path']==root or n['path'].startswith(root+'.')]
    need(nodes and nodes[0]['path']==root,'component_subtree_missing')
    owned={n['path'] for n in nodes}
    def relative(path):
        need(path==root or path.startswith(root+'.') or path.startswith(root+':'),'subtree_external_reference')
        return '$'+path[len(root):]
    for n in nodes:n['path']=relative(n['path'])
    bindings=[];used=set()
    for original in model['bindings']:
        if original['target'].rsplit(':',1)[0] not in owned:continue
        if omit_root_input and original['target']==root+':Input':continue
        b=deepcopy(original);b['target']=relative(b['target'])
        if b['source'].rsplit(':',1)[0] in owned:b['source']=relative(b['source'])
        else:
            need(b['source'] in boundaries,'undeclared_subtree_boundary');used.add(boundaries[b['source']])
            b['source']=boundaries[b['source']];b['kind']='stimulus_port'
        bindings.append(b)
    need(used==set(boundaries.values()) and len(set(boundaries.values()))==len(boundaries),'unused_or_duplicate_subtree_port')
    caches=[]
    for c in model['caches']:
        if c['path'] not in owned:continue
        row={}
        for key,value in c.items():
            row[key]=[relative(p) for p in value] if type(value) is list else (None if value is None else relative(value))
        caches.append(row)
    result={'schema_version':2 if boundaries else 1,'nodes':nodes,'bindings':bindings,'caches':caches}
    if boundaries:result['stimulus_ports']=[{'id':p,'type':'matrix_binary64'} for p in sorted(used,key=lambda v:v.encode('utf-16-be'))]
    return result

def receiver_model(archive,receiver):
    b=archive['bindings'];t=topology(archive);ports={}
    for p in receiver['paths']:
        endpoint='$.'+b['tree']+':Output' if p.get('source_endpoint','section_output')=='tree_output' else '$.'+b['tree']+'.'+t['ports'][p['port']]+':Output'
        ports[endpoint]=p['id']
    need(len(ports)==4,'four_unique_receiver_endpoints')
    return subtree(archive,'$.'+receiver['receiver'],ports)

def tree_model(archive):
    b=archive['bindings'];return subtree(archive,'$.'+b['tree'],{'$.'+b['dataset']+'.Generator1:Output':'source'})

def archive(value,source_isi,count):
    need(value['kind']=='axone_arbor_network_archive' and value['schema_version']==1 and
        all(value[k] is False for k in ('dynamic_checkpoint','training_attested','classifier_attested')) and
        value['lineage_role']=='external_reference_only' and value['sha256']==canonical({k:v for k,v in value.items() if k!='sha256'}),
        'archive_scope_or_digest')
    nodes=single.audit_snapshot(value['graph']);images=single._images(value['class_definitions'])
    need(value['image_definitions_sha256']==canonical(images) and single._classes(nodes)<=set(images),'archive_image_closure')
    declared=set()
    for image in value['class_definitions']:
        need(set(image['dependencies'])<=declared and image['snapshot']['component_class']==
            (image['name'] if image['kind']=='native_required' else image['base_class']),'archive_image_order')
        declared.add(image['name'])
    b=value['bindings'];receivers=b['receivers'];names=[r['receiver'] for r in receivers]
    need(1<=count<=16 and len(receivers)==count and [r['id'] for r in receivers]==[f'r{i}' for i in range(1,count+1)] and
        len(set(names))==count and nodes['$']['child_order']==[b['dataset'],b['tree'],*names] and
        all(n['frequency_hz']=='20000' for n in nodes.values()),'archive_closed_receiver_roster_or_clock')
    generator='$.'+b['dataset']+'.Generator1';need(nodes[generator]['class']=='NPulseGeneratorTransit','ordinary_generator_required')
    for name,v in (('Amplitude',1.),('PulseLength',.001),('Frequency',0.),('Delay',0.),('FrequencyDeviation',0.)):
        need(nodes[generator]['parameters'][name]['binding'] is False and nodes[generator]['parameters'][name]['data']==
            {'type':'binary64','value':struct.pack('>d',v).hex()},'source_parameter:'+name)
    matrix=nodes['$.'+b['dataset']]['parameters']['MatrixData']
    need(matrix['binding'] is False and matrix['data']=={'type':'binary64_matrix','rows':'4','columns':'1',
        'value':[[struct.pack('>d',v).hex()] for v in source_isi]},'exact_source_matrix')
    for r in receivers:
        need(len(r['paths'])==4 and all(len({p[k] for p in r['paths']})==4 for k in ('id','port','membrane','soma')),
            'four_unique_receiving_paths')
        receiver_model(value,r)
    tree_model(value);return nodes

def unchanged(before,after):
    need(before['graph']==after['graph'] and before['bindings']==after['bindings'] and
        before['class_definitions']==after['class_definitions'] and before['image_definitions_sha256']==after['image_definitions_sha256'],
        'restored_or_replayed_physics_changed')

def attachment(before,after,donor,number):
    """Allow exactly one copied donor; no edits to retained nodes or parameters."""
    b=before['bindings'];a=after['bindings'];d=donor['bindings'];prefix=f'P{number}_';tree='$.'+b['tree']
    need(a['dataset']==b['dataset'] and a['tree']==b['tree'] and a['receivers'][:-1]==b['receivers'],'old_binding_roster_changed')
    expected=deepcopy(d['receivers'][0]);expected.update(id=f'r{number}',receiver=f'GrowthNeuron{number}')
    for p in expected['paths']:p.update(port=prefix+p['port'],source_endpoint='section_output')
    need(a['receivers'][-1]==expected,'new_receiver_endpoint_mapping')
    bt=topology(before);dt=topology(donor);wanted=deepcopy(bt)
    roots=[s['id'] for s in bt['sections'] if not s['parent']];need(len(roots)==1,'unique_original_host_root')
    for s in dt['sections']:
        added=deepcopy(s);added['id']=prefix+s['id'];added['parent']=prefix+s['parent'] if s['parent'] else roots[0]
        if not s['parent']:added['attach_segment']=1
        wanted['sections'].append(added)
    for p,s in dt['ports'].items():need(prefix+p not in wanted['ports'],'new_port_collision');wanted['ports'][prefix+p]=prefix+s
    need(topology(after)==wanted,'attachment_is_not_the_declared_topology_extension')
    bm=before['graph']['identity']['model'];am=deepcopy(after['graph']['identity']['model']);old={n['path']:n for n in bm['nodes']}
    actual_tree=next(n for n in am['nodes'] if n['path']==tree);donor_tree=next(n for n in donor['graph']['identity']['model']['nodes'] if n['path']=='$.'+d['tree'])
    need(actual_tree['child_order']==old[tree]['child_order']+[prefix+s['id'] for s in dt['sections']],'new_section_scheduler_order')
    aliases={v['name']:v for v in old[tree]['aliases']};donor_aliases={v['name']:v for v in donor_tree['aliases']}
    for port,section in dt['ports'].items():
        value=deepcopy(donor_aliases[port]);value.update(name=prefix+port,component=prefix+section)
        need(value['property']=='Output','donor_port_not_section_output');aliases[prefix+port]=value
    need(len(actual_tree['aliases'])==len(aliases) and {v['name']:v for v in actual_tree['aliases']}==aliases,'new_port_alias_mapping')
    projected=[]
    for node in am['nodes']:
        if node['path'] not in old:continue
        previous=old[node['path']]
        if node['path'] in ('$',tree):node['child_order']=[v for v in node['child_order'] if v in previous['child_order']]
        if node['path']==tree:
            node['parameters']['Topology']=previous['parameters']['Topology']
            aliases={v['name'] for v in previous['aliases']};node['aliases']=[v for v in node['aliases'] if v['name'] in aliases]
        projected.append(node)
    am['nodes']=projected;am['bindings']=[v for v in am['bindings'] if v['target'].rsplit(':',1)[0] in old]
    am['caches']=[v for v in am['caches'] if v['path'] in old]
    need(am==bm,'retained_physical_model_changed')
    ai={v['name']:v for v in after['class_definitions']}
    need(all(ai.get(v['name'])==v for v in before['class_definitions']),'retained_class_definition_changed')
    actual_nodes={v['path'] for v in after['graph']['identity']['model']['nodes']};expected_nodes=set(old)
    for s in dt['sections']:
        source='$.'+d['tree']+'.'+s['id'];target=tree+'.'+prefix+s['id']
        need(subtree(donor,source,omit_root_input=True)==subtree(after,target,omit_root_input=True),'copied_section_profile_changed')
        expected_nodes|={target+n['path'][1:] for n in subtree(donor,source,omit_root_input=True)['nodes']}
    source='$.'+d['receivers'][0]['receiver'];target='$.'+expected['receiver']
    expected_nodes|={target+n['path'][1:] for n in receiver_model(donor,d['receivers'][0])['nodes']}
    need(actual_nodes==expected_nodes and receiver_model(after,a['receivers'][-1])==receiver_model(donor,d['receivers'][0]),
        'new_receiver_profile_or_extra_nodes')

def observations(doc,frames,arbor):
    need(len(frames)==len(arbor['bindings']['receivers']) and doc['source_events']==frames[0]['source_events'],'source_observation')
    single.audit_identity(doc['tree_before']);single.audit_identity(doc['tree_after'])
    need(doc['tree_before']==doc['tree_after'] and doc['tree_before']['model']==tree_model(arbor),'tree_observation_identity')
    need([r['id'] for r in doc['receivers']]==[r['id'] for r in arbor['bindings']['receivers']],'observation_receiver_roster')
    for row,frame,r in zip(doc['receivers'],frames,arbor['bindings']['receivers']):
        single.audit_identity(row['model_before']);single.audit_identity(row['model_after'])
        need(row['model_before']==row['model_after'] and row['model_before']['model']==receiver_model(arbor,r),'receiver_observation_identity')
        need(row['neuron_events']==frame['neuron_events'] and row['terminal_events']==[frame['terminal_events'][f'path{i}'] for i in range(1,5)],
            'events_disagree_with_whole_trace')

def retained_traces(previous,current,added):
    need(len(current)==len(previous)+int(added) and all(a==b for a,b in zip(previous,current)),'old_receiver_waveform_changed')

def runtime_schema(c):
    need(c.get('kind')=='axone_trained_arbor_growth_condition' and c.get('runtime_execution_allowed') is True and
        c.get('id') in design.transfer.ids(),'bound_runtime_required')
    required=set([c['id'],*design.donor_ids(c['id'])])
    need(all(type(c.get(k)) is dict and set(c[k])==required for k in ('training_bindings','transfer_bindings')),
        'ten_actual_parent_bindings_required')
    for parent in required:
        p=c['training_bindings'][parent];t=c['transfer_bindings'][parent]
        need(p['id']==t['id']==parent and type(p['training_complete']) is bool and type(p['training_state']) is str and p['training_state'] and
            all(type(p.get(k)) is dict for k in ('native_pointer','analysis_pointer','archive','training_report')) and
            all(type(t.get(k)) is dict for k in ('native_pointer','analysis_pointer','arbor_archive')),'actual_parent_record_schema')
    need(c['donor_ids']==design.donor_ids(c['id']) and c['windows_per_condition']==36 and c['receiver_windows_per_condition']==287,
        'runtime_measurement_scope_changed')
    return required

def study(folder,condition,parents,codec):
    """Read all artifacts; does not itself attest closure of the native process."""
    required=runtime_schema(condition)
    folder=folder.resolve(strict=True);s=json.loads((folder/'study.json').read_bytes());rows=s['index'];index(rows)
    need(s['kind']=='axone_trained_arbor_growth_observation' and s['id']==condition['id'] and s['complete'] is True and
        s['windows']==36 and s['receiver_windows']==287 and s['samples_per_window']==30001 and
        s['all_old_traces_preserved'] is True and s['physical_rollback_replays']==15 and s['cold_private_replays']==5 and
        s['donor_order']==condition['donor_ids'] and
        all(s[k] is False for k in ('new_training','classification_evaluated','old_training_attestation_reused')),'study_scope')
    roster={r['path']:r for r in s['artifacts']};used=set()
    need(len(roster)==len(s['artifacts']) and {p.name for p in folder.iterdir()}=={'study.json',*roster} and
        all(p.is_file() and not p.is_symlink() and not p.is_junction() for p in folder.iterdir()),'artifact_inventory')
    def raw(record):
        need(type(record) is dict and record['path'] in roster and record==roster[record['path']],'foreign_or_changed_artifact_record')
        used.add(record['path']);return codec.payload(folder,record)
    def named(name):return raw(roster[name+'.zlib'])
    def doc(name):return json.loads(named(name))
    need(canonical(doc('condition.json'))==canonical(condition),'executed_condition_changed')
    need(set(parents)==required and len(required)==10,'ten_verified_parent_payloads_required')
    prepared={}
    for parent in sorted(required):
        actual=parents[parent]
        report=json.loads(actual['report_raw']);binding=condition['training_bindings'][parent]
        need(report['run_id']==parent and report['training_complete'] is binding['training_complete'] and
            report['state']==binding['training_state'] and report['actual_presentations']==binding['training_presentations'],
            'bound_parent_outcome_changed')
        for suffix,key in (('training','report_raw'),('network','network_raw'),('prepared-arbor','arbor_raw')):
            need(named(parent+'-'+suffix+'.json')==actual[key],'parent_payload_changed')
        prepared[parent]=json.loads(actual['arbor_raw']);archive(prepared[parent],condition['source_isi_s'],1)
        single.archives(json.loads(actual['network_raw']),prepared[parent],actual['report_raw'],condition)
    statuses={r['id']:(r['training_complete'],r['training_state']) for r in s['parents']}
    need(len(s['parents'])==10 and statuses=={p:(json.loads(v['report_raw'])['training_complete'],json.loads(v['report_raw'])['state']) for p,v in parents.items()},
        'negative_parent_outcomes_changed_or_dropped')
    current=prepared[condition['id']];baseline=[];checked=[];number=1
    for row in rows:
        name=row['id'];count=row['receiver_count'];purpose=row['purpose']
        if purpose=='physical_rollback_replay':
            number=count+1;before=doc(f'attach{number}-fault-before-archive.json');after=doc(f'attach{number}-rollback-after-archive.json')
            archive(before,condition['source_isi_s'],count);archive(after,condition['source_isi_s'],count)
            unchanged(current,before);unchanged(before,after);r=doc(f'attach{number}-rollback.json')
            need(r['state']=='RolledBack' and r['attached'] is False and r['physical_rollback_verified'] is True and
                r['reason']=='growth_declared_first_section_failure','wrong_declared_failure_or_rollback')
        elif purpose=='after_attachment':
            before=doc(name+'-before-archive.json');after=doc(name+'-after-archive.json')
            archive(before,condition['source_isi_s'],count-1);archive(after,condition['source_isi_s'],count);unchanged(current,before)
            donor=prepared[condition['donor_ids'][count-2]];attachment(before,after,donor,count)
            r=doc(name+'-attachment.json')
            need(r['state']=='Attached' and r['attached'] is True and r['old_objects_parameters_and_bindings_preserved'] is True and
                r['clock_preserved'] is True and all(r[k] is False for k in ('training_attested','classification_verified','old_certificates_reused',
                    'live_model_calculated','live_model_reset','dynamic_checkpoint_restored')),'attachment_report_scope')
            current=after
        elif purpose=='cold_private_checkpoint':
            checkpoint=doc(name+'-archive.json');archive(checkpoint,condition['source_isi_s'],count);unchanged(current,checkpoint)
            need(row['sandbox']==roster[row['sandbox']['path']],'sandbox_record_changed');single.sandbox(json.loads(raw(row['sandbox'])))
        raws=[raw(r['trace']) for r in row['traces']]
        frames=[single.trace(v,condition['expected_source_ticks']) for v in raws]
        observations(json.loads(raw(row['events'])),frames,current)
        if purpose!='initial_host':retained_traces(baseline,raws,purpose=='after_attachment')
        if purpose in ('initial_host','after_attachment'):baseline=raws
        checked.append({'id':name,'receiver_count':count,'samples':30001,'receiver_trace_sha256':[v['trace_sha256'] for v in frames]})
    need(used==set(roster),'unexamined_or_extra_artifacts')
    return {'artifact_analysis_complete':True,'native_execution_verified_by_this_function':False,
        'parent_provenance_verified_by_this_function':False,'condition_id':condition['id'],
        'windows':36,'samples':1080036,'receiver_windows':287,'receiver_samples':8610287,'frames':checked,
        'new_training':False,'classification_evaluated':False,'actual_parent_count':10}
