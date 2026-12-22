"""One registered development job, separate directories for fitting and cold recognition."""
import argparse
import json
from pathlib import Path
import shutil
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.packet_project_worker import properties, run, sha, write
from TimeLearner.limits.protocol import EXACT, TOLERANT, classify, fixed


def task(method, family, target, rule, calibration):
    center = fixed(target)
    return dict(train=True, model='', method=method, robust=True, baseline=family, target=list(center),
                inputs=[], calibration=dict(version=2,rule=rule,rows=[
                    dict(ticks=list(fixed(x)),label=classify(center,x,rule)[1]) for x in calibration]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('node', type=int, choices=[4,11,12,17])
    parser.add_argument('executable',type=Path)
    parser.add_argument('expected_sha')
    parser.add_argument('folder',type=Path)
    parser.add_argument('method',choices=['A','D'])
    parser.add_argument('rule',choices=[EXACT,TOLERANT])
    parser.add_argument('target',type=int,nargs=2)
    parser.add_argument('--calibration',type=int,nargs=2,action='append',required=True)
    parser.add_argument('--training',type=int,nargs=2,action='append',
                        help='Additional development examples. Never use a calibration or held-out input.')
    parser.add_argument('--stem',type=float,nargs=2,metavar=('GAIN','TURN_ON'),
                        help='Controlled departure from the nominal common stem (A only).')
    parser.add_argument('--first-contact',action='store_true',
                        help='Add a separate distal site for the first pulse (D only).')
    parser.add_argument('--fixed-geometry',action='store_true',
                        help='Use the common geometry for 167/166/167 ticks without structural updates.')
    parser.add_argument('--presentations',choices=['active','disabled','omit-center'],
                        help='Independent labelled physical source. No assigned target in the learner.')
    parser.add_argument('--family',type=int,choices=[1,2],default=1)
    parser.add_argument('--resume-structure',type=Path)
    parser.add_argument('--adjust',choices=['zero','R','C','RC','fixed','joint','structure',
                                            'single','threshold','history','historyRC'])
    parser.add_argument('--penalty',type=int,choices=range(1,9),default=1)
    parser.add_argument('--scope',type=int,choices=[1,2,4],default=4)
    parser.add_argument('--rank',type=int,choices=range(4),default=0)
    parser.add_argument('--topology',choices=['fork','soma'],
                        help='Two paths with a common section or two independent paths to the soma.')
    parser.add_argument('--limit',type=int,default=900)
    parser.add_argument('--cold',type=Path,help='Successful training folder')
    parser.add_argument('--present',type=int,nargs='+',action='append')
    parser.add_argument('--export',action='store_true',help='Export the confirmed graph to project/network')
    parser.add_argument('--shape-level',type=int,choices=[2,3,4,5],
                        help='Dendrite length, fork, separate dendrites, extra contact.')
    parser.add_argument('--path-search',choices=['lengths','stem'],
                        help='Use measured relative terminal arrivals. Optionally probe the common stem.')
    parser.add_argument('--contact-search',action='store_true',
                        help='Probe the two limiting contact shifts from a common dendrite.')
    parser.add_argument('--group-threshold',action='store_true',
                        help='Estimate threshold shifts on observed training groups only.')
    parser.add_argument('--approximation',choices=['few_false','few_missed','balanced'],
                        help='Separate experimental operating point. Does not confer strict admission.')
    a = parser.parse_args()
    base = Path('/media/user/Data' if a.node==17 else '/home/user')/'Nmsdk-TimeLearner-Research'
    template = Path(__file__).resolve().parents[4]/'Bin/Configs/SpikeSamples/StructTrain/Packet25'/('C3-'+a.method)
    if a.expected_sha!=sha(a.executable):
        raise ValueError('binary mismatch')
    job = task(a.method,a.family,[20,*a.target,520],a.rule,[[20,*p,520] for p in a.calibration])
    if a.training:
        job['calibration']['training'] = [list(fixed([20,*p,520])) for p in a.training]
    if a.stem:
        job['calibration']['stem'] = dict(gain=a.stem[0],turn_on=a.stem[1])
    if a.first_contact:
        job['calibration']['first_contact'] = True
    if a.fixed_geometry:
        job['calibration']['fixed_geometry'] = True
    from TimeLearner.limits.labelled_reader import design
    rows,_ = design(job)
    if a.presentations:
        if a.stem or a.fixed_geometry or a.first_contact or a.training:
            raise ValueError('no external model settings in presentation mode')
        if a.presentations=='omit-center':
            if a.rule!='tolerant':
                raise ValueError('no positive class without the center')
            rows = [r for r in rows if r['ticks']!=job['target']]
        job.update(target=[],calibration=dict(version=3,rule=a.rule,rows=rows,
                   plastic=a.presentations!='disabled'))
        design(job)
    if a.shape_level:
        if a.method!='D' or not a.presentations or a.presentations=='disabled' or a.family!=1 or a.adjust or a.topology:
            raise ValueError('geometry search requires a plastic branch')
        job['calibration']['shape_level']=a.shape_level
    if a.path_search:
        if a.method!='A' or not a.presentations or a.presentations=='disabled' or a.family!=1 or a.adjust:
            raise ValueError('path search requires a plastic axon')
        job['calibration']['path_search']=a.path_search
    if a.contact_search:
        if a.method!='D' or not a.presentations or a.presentations=='disabled' or (a.family!=1 and not a.adjust):
            raise ValueError('paired search requires a plastic dendrite')
        job['calibration']['contact_search']='paired'
    if a.group_threshold:
        if not a.presentations or a.rule!=TOLERANT or a.adjust in ('threshold','history','historyRC'):
            raise ValueError('group correction requires isolated tolerant presentations')
        job['calibration']['threshold_rule']='groups'
    if a.approximation:
        if not a.presentations or a.group_threshold or a.family!=1 or a.adjust:
            raise ValueError('approximation requires isolated presentations')
        job['calibration']['approximation']=a.approximation
    if a.topology:
        job['calibration']['topology'] = a.topology
    if bool(a.resume_structure)!=bool(a.adjust):
        raise ValueError('missing continuation setting')
    if a.penalty!=1 and a.adjust not in ('threshold','history','historyRC'):
        raise ValueError('cost requires history')
    if a.resume_structure:
        from TimeLearner.limits.labelled_reader import verify
        initial=verify(a.resume_structure)
        if (not initial['success'] or initial['family']!=1 or a.family!=2 or
                initial['method']!=a.method or initial['target']!=[20,*a.target,520]):
            raise ValueError('different task or missing model')
        previous=properties(a.resume_structure/'project')
        job['calibration']['continuation']=dict(version=1,mode=a.adjust,
            source=previous['PacketCalibration'],model=json.loads(previous['PacketModel']))
        if a.adjust in ('fixed','joint','structure','single'):
            job['calibration']['continuation'].update(version=2,scope=a.scope,rank=a.rank)
        elif a.scope!=4 or a.rank:
            raise ValueError('scope requires a paired continuation')
        elif a.adjust in ('threshold','history','historyRC'):
            from TimeLearner.limits.history_panel import history_panel
            job['calibration']['continuation'].update(version=3,penalty=a.penalty,
                                                      fragments=history_panel(rows))
    design(job)
    job.update(binary=a.expected_sha,node=a.node,limit=a.limit)
    if a.export:
        job.update(export=True)
    if a.cold:
        original = json.loads((a.cold/'job.json').read_bytes())
        state = properties(a.cold/'project')
        if (not (a.present or a.export) or state['PacketPhase']!='Done' or not state['PacketModel']
                or any(job[k]!=original[k] for k in job if k not in ('limit','node','export'))):
            raise ValueError('invalid training source')
        job.update(train=False,model=state['PacketModel'],inputs=dict(version=2,windows=a.present) if a.present else [])
    elif a.present:
        raise ValueError('no test inputs while training')
    execute(a,job,base,template)


def execute(a,job,base,template):
    root = a.folder.resolve()
    root.mkdir()
    runtime = root/'runtime'
    runtime.mkdir()
    exe = runtime/'NeuroModelerConsole'
    shutil.copy2(a.executable,exe)
    shutil.copy2(a.executable.with_suffix('.ini'),exe.with_suffix('.ini'))
    loader = []
    if a.node!=17:
        if a.node==12:
            ld = base/'d7-rx-01/lib/ld-linux-x86-64.so.2'
        else:
            ld = runtime/'ld-linux-x86-64.so.2'
            shutil.copy2(base/'autonomous-59/runtime/Release'/ld.name,ld)
        loader = [ld,'--library-path',base/'d7-rx-01/lib']
    write(root/'job.json',job)
    write(root/'source.json',dict(binary=sha(exe),ini=sha(exe.with_suffix('.ini')),
          template={p:sha(template/p) for p in ('Project.ini','Model_00.xml','Parameters_00.xml','Interface.xml')},
          loader=sha(loader[0]) if loader else None,trained_on=sha(a.cold/'job.json') if a.cold else None))
    run(root/'project',template,root/'job.json',exe,loader,a.node)
    if a.presentations and not a.cold:
        write(root/'assessment.json',dict(target=[20,*a.target,520],training=sha(root/'job.json'),
              parameters=sha(root/'project/Parameters_00.xml')))
    state = properties(root/'project')
    usage = json.loads((root/'project/usage.json').read_bytes())
    print(root.name,usage['code'],usage['wall'],state.get('PacketPhase'),state.get('PacketError'),
          state.get('PacketWindows'),state.get('PacketResponses'),flush=True)
    phases = ('AwaitTeacher','Failed') if 'queries' in job['calibration'] else ('Done','Failed')
    if usage['code']!=0 or state.get('PacketPhase') not in phases:
        raise RuntimeError('incomplete worker')
    if a.export and state.get('PacketPhase')=='Done':
        if (state.get('PacketExportError')!='' or state.get('PacketExportDirectory')!=''
                or not (root/'project/network/connections.json').is_file()):
            raise RuntimeError('export failed: '+str(state.get('PacketExportError')))


if __name__=='__main__':
    main()
