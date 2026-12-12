"""Compare sealed, preselected Train snapshots. No learning or classification."""
import hashlib,struct,copy
from p8_sealed_window_diagnostic import need,read_json
from p8_train_points import POINTS,FOLDER,read_points

BASE='Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P5/all-spans-local-m4-source-v1/'


def validate_configs(span,initial,feedback,raw):
    common=[]
    refs=[]
    need(len(raw)==2,'two_configs')
    for role,blob in zip(('frozen','plastic'),raw):
        cfg=read_json(blob)
        tag=f'{initial}_{feedback}_{role}'
        label=f'span{span}_{tag}'
        path=BASE+label+'.json'
        need(cfg.pop('id')==label and cfg.pop('plasticity_enabled') is (role=='plastic') and
             cfg.pop('source_prototype_workspace_path')=='Bin/'+BASE.replace('all-spans-local-m4-source-v1','local-m4-v1')+tag+'.json',
             'prototype_identity')
        need(cfg['method']=={'activity':'receiver_activity','teacher':'physical_teacher'}[feedback] and
             cfg['span_ms']==span and cfg['M']==4 and cfg['frequency_hz']==20000 and cfg['end_tick']==30000 and
             cfg['learning_presentations']==120 and cfg['maximum_presentations']==128 and
             len(cfg['source_isi_s'])==4 and len(cfg['initial_delay_ticks'])==4,'prototype_profile')
        refs.append(dict(workspace_path=path,record=dict(bytes=len(blob),sha256=hashlib.sha256(blob).hexdigest())))
        common.append(cfg)
    need(common[0]==common[1],'prototype_pair')
    return common[0],refs


def binding(case,ref,profile,initial,feedback,role):
    cfg=copy.deepcopy(case['training_binding'])
    target,=cfg['receiver_targets']
    span=profile['span_ms']
    method=feedback+'_'+role
    need(cfg.pop('id')==f'p8_training_inputs_span{span}_r01_same_offset7_{initial}_{method}' and
         cfg.pop('prototype')==ref and cfg.pop('method')==method and
         target.pop('plasticity_enabled') is (role=='plastic') and
         target['original_row']['id']==target['target_sample_id']=='matrix_7' and
         cfg['physical_and_algorithm_parameters']['initial_delay_ticks']==profile['initial_delay_ticks'],
         'bound_prototype')
    return cfg


def compare(frozen,plastic):
    for series in (frozen,plastic):
        need([q['index'] for q in series]==list(POINTS) and series[0]['state']=='read' and
             all(q['state'] in ('read','absent','incomplete') for q in series),'paired_schedule')
    result=[]
    for f,p in zip(frozen,plastic):
        row=dict(index=f['index'],frozen=f['state'],plastic=p['state'],matched=False)
        if f['state']==p['state']=='read':
            left,right=f['observed'],p['observed']
            need(all(f[k]==p[k] for k in ('purpose','source_sha256','receiver_sha256')) and
                 all(left[k]==right[k] for k in ('source_ticks','sample_id','ordinal')) and
                 left['ordinal']==row['index'],'paired_source_and_receiver')
            if row['index']==0:
                need(all(f[k]==p[k] for k in ('tree_sha256','delay_seconds','delay_grid_ticks')),'paired_initial_tree')
            row.update(matched=True,delay_delta_ticks=[b-a for a,b in zip(f['delay_grid_ticks'],p['delay_grid_ticks'],strict=True)],
                       terminal_counts=[left['terminal_counts'],right['terminal_counts']],
                       output_counts=[left['output_events'],right['output_events']],
                       spread_ticks=[f['spread_ticks'],p['spread_ticks']])
            row['spread_delta_ticks']=None if None in row['spread_ticks'] else p['spread_ticks']-f['spread_ticks']
        result.append(row)
    return result


def declarations(span,initial,feedback,raw,cases,reference):
    profile,refs=validate_configs(span,initial,feedback,raw)
    need(len(cases)==2,'two_cases')
    left,right=[binding(c,r,profile,initial,feedback,k) for c,r,k in zip(cases,refs,('frozen','plastic'))]
    need(left==right,'identical_nonintervention_binding')
    need(all(cases[0][k]==cases[1][k] for k in ('calibration_declaration','source_evaluation_record')),'same_cal_and_test')
    target,=left['receiver_targets']
    row=target['original_row']
    bits=[struct.pack('>d',v).hex() for v in row['isi_s']]
    need(target['isi_binary64_be']==bits==reference['isi_binary64_be'] and reference['span_ms']==span and
         reference['row']==row['id'] and len(bits)==4,'historical_train')
    need(left['training_input_policy']['one_ordinary_generator_full_packet_to_every_path'] is True and
         left['training_input_policy']['pulse_ordinal_routing'] is False and
         left['physical_and_algorithm_parameters']['source']['generator']=='NPulseGeneratorTransit','routing')
    return dict(span_ms=span,feedback=feedback,initial=initial,source_ticks=row['expected_source_ticks'],
                prototype_ticks=profile['expected_source_ticks'],isi_binary64_be=bits,matched_managed=reference['attempt'],
                attempts=[c['native_attempt_id'] for c in cases])


def read_pair(archives,span,initial,feedback,raw,case_blobs,reference):
    cases=list(map(read_json,case_blobs))
    need(len(archives)==2 and archives[0].root!=archives[1].root,'distinct_archives')
    declared=declarations(span,initial,feedback,raw,cases,reference)
    roles=('frozen','plastic')
    for a,c,blob in zip(archives,cases,case_blobs):
        need(a.raw('inputs/runtime-case.json')==blob,'runtime_git_bytes')
        need(read_json(a.raw(FOLDER+'case.json'))==c and c['native_attempt_id']==a.root.name,'sealed_case')
    samples=[read_points(a,span,feedback+'_'+k,initial) for a,k in zip(archives,roles)]
    contrasts=compare(*samples)
    return dict(declaration=declared,observations=samples,contrasts=contrasts,selected_files=[len(a.verify_after()) for a in archives],
                classification_evaluated=False,convergence_assessed=False)

