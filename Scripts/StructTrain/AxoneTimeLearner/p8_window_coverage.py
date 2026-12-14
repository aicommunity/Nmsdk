"""Audit bytes of closed window streams. This does not score a trial."""
import re,zlib
from p8_sealed_window_diagnostic import expand,need,read_json
from p8_train_points import FOLDER

EVAL='native-gate/native/P8ScientificEvaluation/'
EVAL_COUNTS={'IndependentTest':257,'HistoricalReadout':8,'ColdTargetReplay':1}


def plan(phase,maximum,local=False):
    for i in range(maximum):
        stem=('cal' if phase=='Cal' else phase+'_' if phase in EVAL_COUNTS else phase.lower())+str(i)
        meta='cal-window'+str(i) if phase=='Cal' else stem
        files=dict(meta=meta+'.json.zlib',dense=stem+'.csv.qcf')
        if phase=='Train' and local:files['feedback']=stem+'-feedback.csv.qcf'
        yield files


def group(files,phase,maximum,local=False):
    seen=set()
    rows=[]
    for i,names in enumerate(plan(phase,maximum,local)):
        present=[n for n in names.values() if n in files]
        seen.update(present)
        state='absent' if not present else 'candidate' if len(present)==len(names) else 'incomplete'
        rows.append((state,names))
    return rows,seen


def compact(states):
    ranges=[]
    for i,state in enumerate(states):
        if not ranges or ranges[-1][2]!=state:ranges.append([i,i,state])
        else:ranges[-1][1]=i
    return ranges


def verify_stream(a,folder,name,record):
    from p8_scientific_dense_reading import FramedArtifactReader
    reader=FramedArtifactReader(a.frame(folder,record,name),record)
    lines=0
    last=None
    for block in reader.chunks():
        lines+=block.count(b'\n')
        last=block[-1:]
    need(reader.verification() and last==b'\n' and lines==30002,'stream_line_count')
    return record['raw_bytes']


def verify_entry(a,folder,phase,i,names,cal_size):
    e=expand(a.raw(folder+names['meta']))
    need(e['capture_complete'] is True and e['traces']['samples']==30001,'declared_capture')
    if phase in EVAL_COUNTS or phase=='Cal':
        expected=('Characterization','Candidate','Confirmation')[i//cal_size] if phase=='Cal' else phase
        need(e['ordinal']==i and e['phase']==expected,'phase_ordinal')
    streams=set(names)-{'meta'}
    need(set(e['traces'])==streams|{'samples'},'expected_streams')
    return sum(verify_stream(a,folder,names[k],e['traces'][k]) for k in sorted(streams))


def audit(a,evaluation=False):
    folder=EVAL if evaluation else FOLDER
    local=False
    n=0
    if evaluation:
        lines=a.raw('native-gate/native-inputs/P8_evaluation_phase_packet').splitlines()
        head=read_json(lines[0])
        need(len(lines)==4 and head['requests']==3 and head['kind']=='axone_p8_scientific_evaluation_phase_packet',
             'evaluation_packet')
        counts=EVAL_COUNTS
        for line,(phase,size) in zip(lines[1:],counts.items()):
            request=read_json(line)['request']
            need(request['first_ordinal']==0 and request['phase']==phase and request['frequency_hz']==20000 and
                 len(request['trials'])==size and all(t['end_tick']==30000 for t in request['trials']),'evaluation_grid')
    else:
        c=read_json(a.raw('inputs/runtime-case.json'))
        b=c['training_binding']
        count=b['receiver_count']
        need(c['native_attempt_id']==a.root.name and count in (1,2) and b['M']==4 and
             b['end_tick']==30000 and b['frequency_hz']==20000,'P8_scope')
        local=b['method'].startswith(('activity_','teacher_'))
        cal=c['calibration_declaration']
        n=len(cal['foil_sample_ids'])+cal['unique_target_classes']
        need(cal['maximum_global_presentations']==3*n,'cal_phase_limit')
        counts=dict(Train=128*count,Joint=count,Cal=3*n)
    names={f[len(folder):] for f in a.files if f.startswith(folder)}
    seen=set()
    result={}
    for phase,maximum in counts.items():
        rows,covered=group(names,phase,maximum,local)
        seen.update(covered)
        states=[]
        errors=[]
        total=0
        for i,(state,entry) in enumerate(rows):
            if state=='candidate':
                try:
                    total+=verify_entry(a,folder,phase,i,entry,n)
                    state='byte_verified'
                except (ValueError,KeyError,TypeError,IndexError,zlib.error) as err:
                    errors.append([i,type(err).__name__,str(err)[:120]])
                    state='rejected'
            states.append(state)
        result[phase]=dict(maximum=maximum,byte_verified=states.count('byte_verified'),
            incomplete=states.count('incomplete'),absent=states.count('absent'),rejected=len(errors),
            ranges_inclusive=compact(states),errors=errors[:5],verified_raw_bytes=total)
    others=sorted(k for k in names-seen if k.endswith('.csv.qcf') or
        re.fullmatch(r'(?:train|joint|cal-window|IndependentTest_|ColdTargetReplay_|HistoricalReadout_)\d+\.json\.zlib',k))
    need(not others,'unexpected_window_member_'+str(others[:2]))
    return dict(attempt=a.root.name,phases=result,selected_files=len(a.verify_after()),
                whole_run_accepted=False,classification_evaluated=False,numeric_semantics_read=False)

