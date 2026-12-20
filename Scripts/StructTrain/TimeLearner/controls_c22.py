"""C22 controls. Do not release any recognition rows when testing the C16 rescue."""
import subprocess
from .compare_c16 import windows
from .packet_family_study import require, observation, properties, read, write, settings
from .allocate_c22 import BINARY


def check_fit(folder,tools,mode,case):
    t=read(folder/(case+'.json'))
    require(t['train'] and not t['inputs'] and not t['model'] and len(t['calibration'])==16,'open rows')
    data=''.join(' '.join(map(str,row))+'\n' for row in [t['target'],*t['calibration']])
    p=subprocess.run([tools/'check_c21_fit',mode],input=data,text=True,capture_output=True,timeout=240)
    require(p.returncode in (0,2),'control failure')
    return dict(x.split(' ',1) for x in p.stdout.splitlines())


def equations(folder,tools):
    summary={}
    for tag,file,tool in [('D','D333.in','D22.txt'),('A','A.in','A22.txt')]:
        out=subprocess.check_output([tools/'check_d336_a276',tag],input=(folder/file).read_text(),
                                    text=True,timeout=360)
        require(out==(folder/tool).read_text(),'interventions '+tag)
    for n in range(16,22):
        case='C'+str(n)
        ref=read(folder/(case+'-fit.json'))
        for method in ('A-route','D-early','D-restore'):
            require(check_fit(folder,tools,method,case)==ref[method],'training '+case+' '+method)
        d,a=ref['D-restore'],ref['A-route']
        if n!=16:require(d==ref['D-early'],'unexpected rescue '+case)
        else:
            require(ref['D-early']==dict(refused='branch projection budget') and
                    d['branch'].startswith('5 0 -3 '),'wrong recovery')
        g,level=map(float,a['stem'].split())
        summary[case]=dict(shift=int(d['branch'].split()[2]),
             edited_lengths=int(a['search'].split()[-1]),collision=int(a['collision'].split()[0]),
             stem_parameters=int(g!=2.1598832842500046)+int(level!=.019279869369902336),
             dendritic_parameters=sum(x!=y for x,y in zip(map(float,d['settings'].split()[5:]),
                                                           [86e6,86e6,1.,1.])))
    return summary


def recovery(folder,previous,issue=False):
    """Cold target only. Match all training traces before launching one reload."""
    new=folder/'D-C16/D-C16-train'
    old=previous/'D-gap/D-gap-train'
    job=read(new.with_suffix('.json'))
    require(job==dict(read(old.with_suffix('.json')),baseline=8,binary=BINARY),'changed task')
    traces,m,_,graph=observation(new,new.with_suffix('.json'))
    _,prior,_,_=observation(old,old.with_suffix('.json'))
    settings('D-restore',m,read(folder/'open/C16-fit.json')['D-restore'])
    require(len(traces)==51 and all(m[x]==prior[x] for x in (
            'request','threshold','confirmed_tick','isolated_offset_ticks','fallback_step')) and
            m['fallback_step']==5 and m['isolated_offset_ticks']==-3,'rescue')
    require(list(windows(new))==list(windows(old)),'changed training trace')
    model=properties(new)['PacketModel']
    cold=new.with_name('D-C16-cold')
    old_cold=old.with_name('D-gap-cold')
    params=dict(read(old_cold.with_suffix('.json')),baseline=8,binary=BINARY,model=model)
    require(params['inputs']==[job['target']] and not params['train'],'single target')
    if issue:
        write(cold.with_suffix('.json'),params)
        return
    require(params==read(cold.with_suffix('.json')),'reload task')
    one,saved,_,g=observation(cold,cold.with_suffix('.json'))
    require(len(one)==1 and saved==m and graph==g and
            list(windows(cold))==list(windows(old_cold)),'reloaded trace')
    return dict(training_windows=51,cold_windows=1,threshold=m['threshold'],graph=graph,
                train_cpu=read(new/'usage.json')['cpu'],cold_cpu=read(cold/'usage.json')['cpu'])
