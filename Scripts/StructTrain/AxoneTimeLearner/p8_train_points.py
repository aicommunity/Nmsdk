"""Prespecified observations only, never promote a partial run to complete."""
from p8_sealed_window_diagnostic import expand, need, read_json

POINTS=(0,4,34,64,94,124)
FOLDER='native-gate/native/P8ScientificTrainCal/'


def purpose(index):
    need(type(index) is int and index in POINTS,'fixed_point')
    if index==0:return 'CapturingReferences'
    if index==124:return 'FinalVerification'
    return 'LocalPlasticity'


def read_points(archive,span,method,initial):
    from p8_scientific_parent_reading import TreeHistory,identity,ordered_paths,digest
    c=read_json(archive.raw(FOLDER+'case.json'))
    cfg=c['training_binding']
    target,=cfg['receiver_targets']
    row=target['original_row']
    rid=target['receiver_id']
    need(c['native_attempt_id']==archive.root.name and cfg['M']==4 and cfg['span_ms']==span and
         cfg['method']==method and cfg['initial']==initial and cfg['frequency_hz']==20000 and
         cfg['end_tick']==30000 and rid=='R01' and row['id']==target['target_sample_id']=='matrix_7' and
         target['learning_presentations']==120 and target['maximum_presentations']==128 and
         target['teacher_enabled'] is method.startswith('teacher_') and
         target['plasticity_enabled'] is method.endswith('_plastic'),'case_binding')
    tree=TreeHistory(c)
    points=[]
    first=None
    for i in POINTS:
        stem=FOLDER+'train'+str(i)
        names=[stem+ext for ext in ('.json.zlib','.csv.qcf','-feedback.csv.qcf')]
        present=[name in archive.files for name in names]
        if not all(present):
            points.append(dict(index=i,state='incomplete' if any(present) else 'absent',present=present))
            continue
        need(i==0 or first is not None,'missing_baseline')
        e=expand(archive.raw(names[0]))
        need(e['purpose']==purpose(i) and e['input_index']==0 and e['receiver_id']==rid,'matched_input')
        # The first snapshot establishes and checks the declared baseline.
        # Only subsequent observations have a preceding transition to freeze.
        fixed=i!=0 and not target['plasticity_enabled']
        previous=tree.sha
        delays=tree.observe(e['tree_model_identity'],rid,frozen=fixed)
        if fixed:need(previous==tree.sha,'frozen_tree_changed')
        model=e['identity']
        receiver=identity(e['receiver_model_identity'],4)
        need(model['tree_sha256']==tree.sha and model['receiver_sha256']==receiver and
             model['frequency_hz']==20000 and model['paths']==ordered_paths([rid],rid) and
             e['evidence']['observation']['specification']['pattern_hash']==digest(row['isi_s']),'observed_model')
        if i==0:first=(receiver,model['source'])
        need(first==(receiver,model['source']),'constant_bank_source')
        observed=archive.window('Train',i,dict(end_tick=30000,source_ticks=row['expected_source_ticks'],
                                             sample_id=row['id']),local=True)
        ticks=None
        if observed['train_prefix']['packet_preserved']:
            ticks=[v[k] for k,v in enumerate(observed['terminal_ticks'])]
        points.append(dict(index=i,state='read',purpose=purpose(i),observed=observed,
                           delay_seconds=delays,delay_grid_ticks=[round(d*20000) for d in delays],
                           tree_sha256=tree.sha,receiver_sha256=receiver,source_sha256=digest(model['source']),
                           diagonal=ticks,spread_ticks=max(ticks)-min(ticks) if ticks else None))
    archive.verify_after()
    return points

