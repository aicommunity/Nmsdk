"""Supplementary instrument for the common segment, never a C20 admission."""
import json
from .controls_c20 import source
from .guard_c17r import check_usage
from .packet_family_study import require, observation, read, write, properties
from .compare_c16 import windows
from .packet_project_reader import ROW
from .common_temporal_allocation import training_controls


def probe(root):
    # Reuse a project with an unmodified common segment to observe rises and falls.
    prior=read(source(root.parent,'C19/A-joint/A-joint-cold.json'))
    model=json.loads(prior['model'])['request']
    require(not prior['train'] and model['gain']==2.1598832842500046
            and model['turn_on']==.019279869369902336,'nominal instrumentation')
    a=read(root/'A-S/A-S-train.json')
    require(a['train'] and not a['inputs'],'training only')
    t=a['target']
    row=training_controls(tuple(t))[4]
    return dict(prior,phase='pair',node=4,inputs=[t,list(row.ticks)],start=0)


def issue(root):
    path=root/'diagnostic/A-joint'
    path.mkdir(parents=True)
    write(path/'A-joint-pair.json',probe(root))


def equal_potential(run):
    a,b=windows(run)
    return all(x[3]==y[3] for x,y in zip(ROW.iter_unpack(a),ROW.iter_unpack(b)))


def verify(root):
    path=root/'diagnostic/A-joint/A-joint-pair'
    job=probe(root)
    cost=check_usage(path,job)
    rows,_,_,graph=observation(path,path.with_suffix('.json'))
    require(len(rows)==2 and graph==read(source(root.parent,'C19/A-joint/training.json'))['proof']['graph'],
            'instrument signature')
    transitions=json.loads(properties(path)['PacketEvidence'])['stem_trains']
    require(len(transitions)==2 and all([x[1] for x in t]==[1,0]*4 for t in transitions),'transitions')
    starts=[[x[0] for x in t[::2]] for t in transitions]
    ends=[[x[0] for x in t[1::2]] for t in transitions]
    require(starts[0]==starts[1] and ends[0]!=ends[1] and equal_potential(path),'training collision')
    return dict(starts=starts,ends=ends,inputs=job['inputs'],cpu=cost['cpu'],wall=cost['wall'],
                equal_potential=True,model_source='C19',classification=False)
