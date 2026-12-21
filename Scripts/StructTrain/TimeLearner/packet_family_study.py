"""S25 matched comparison. Allocation and evidence stay on the separate reader."""
from pathlib import Path
import json
import time
from .common_temporal_comparison import require, calibrate, digest, measure, evaluate, packet
from .common_temporal_allocation import verify_seal, training_controls, contrast_group
from .packet_project_worker import write, sha, properties
from .packet_project_reader import read, observation

FAMILIES = {'S':1,'RC':2,'full':0,'if':3,'R':3,'gap':4,'sync':4,'tip':5,'joint':5,'pair':6,'edges':6,'route':7,'early':7,'restore':8,'coupled':8,'split':9,'first':10,'scale':11,'direct':12,'staged':13,'transfer':14,'half':15,'translate':16,'fixed':17,'displaced':18,'policy':19,'capacity':20,'eighths':21}
PHASES = ('part0','part1','part2','cold')
NODES = (17,11,4,17)


def sealed(folder):
    seal = folder/'sealed'
    c = read(seal/'commitment.json')
    design, prior = verify_seal(seal,c)
    return c,design,prior


def setup(folder, binary, methods, source=None):
    if source:
        import shutil
        folder.mkdir(parents=True)
        shutil.copytree(source/'reader/sealed',folder/'sealed')
    c,d,_ = sealed(folder)
    write(folder/'experiment.json',dict(binary=binary,design=c['design'],methods=methods,
                                      sealed=c['sealed'],start=time.time()))
    for m in methods:
        root=folder/m
        root.mkdir()
        write(root/(m+'-train.json'),job(folder,m,'train'))


def job(folder, m, phase, admission=None):
    c,d,_=sealed(folder)
    conf=read(folder/'experiment.json')
    require(m in conf['methods'] and c['design']==conf['design'] and c['sealed']==conf['sealed'],'family')
    method, family=m.split('-')
    require(family not in ('R','if') or m in ('D-R','A-if'),'wrong restricted method')
    require(family not in ('gap','sync') or m in ('D-gap','A-sync'),'wrong selective method')
    require(family not in ('tip','joint') or m in ('D-tip','A-joint'),'wrong C17R method')
    require(family not in ('pair','edges') or m in ('D-pair','A-edges'),'wrong C20R method')
    require(family!="route" or m=="A-route","wrong A273 method")
    require(family!="displaced" or m=="D-displaced","wrong D424 method")
    require(family!="fixed" or m=="D-fixed","wrong D421 method")
    require(family!="translate" or m=="D-translate","wrong D415 method")
    require(family!="half" or m=="D-half","wrong D403 method")
    require(family!="transfer" or m=="D-transfer","wrong D400 method")
    require(family!="staged" or m=="D-staged","wrong staged method")
    require(family!="direct" or m=="D-direct","wrong direct method")
    require(family!="eighths" or m=="D-eighths","wrong D444 method")
    require(family!="capacity" or m=="D-capacity","wrong close-pair method")
    require(family!="scale" or m=="D-scale","wrong D355 method")
    require(family!="first" or m=="D-first","wrong D349 method")
    require(family!="split" or m=="D-split","wrong D341 method")
    require(family!="coupled" or m=="A-coupled","wrong A295 method")
    require(family!="restore" or m=="D-restore","wrong D336 method")
    require(family!="early" or m=="D-early","wrong D333 method")
    params=dict(binary=conf['binary'],target=list(d.target.ticks),method=method,phase=phase,
                robust=True,baseline=FAMILIES[family],calibration=[list(x.ticks) for x in d.calibration[1:]])
    if phase=='train':
        return dict(params,inputs=[],model='',train=True,node=17,limit=3600 if method=='D' else 2100)
    require(phase in PHASES and admission and admission['variant']==m and
            admission['proof']['protocol']==c['design'] and
            digest(admission['proof'])==admission['sha'] and
            digest([admission['proof']['trained'],json.loads(admission['model'])])==admission['proof']['graph'],
            'no valid admission for this model')
    i=PHASES.index(phase)
    start=d.test.index(d.target) if i==3 else 11*i
    return dict(params,inputs=[list(x.ticks) for x in d.test[start:start+(1 if i==3 else 11)]],
                start=start,model=admission['model'],train=False,node=NODES[i],limit=600 if i==3 else 1800)


def allocate_new(folder, parent, binary, methods, commits):
    """One draw only, with C15 and all possible C15 training probes excluded."""
    import os
    from .common_temporal_allocation import seal, early_probes, middle_controls, check_contrasts
    prev, d, prior = sealed(parent)
    require(prev['design']=='0351111996e6102d4e1978bfbf3fd16bf814436a22706092fc42fd7b5274c837'
            and prev['sealed']=='3f91c6325b47af41e511b18bc13ae3f3a6b879726f7fdae49672c2025715a0b4',
            'S25 requires C15')
    decl=read(parent/'sealed/allocation.json')['declaration']
    ticks=d.target.ticks
    banned=list(dict.fromkeys([*prior,*d.calibration,*d.test,*training_controls(ticks),
                              *early_probes(ticks),*middle_controls(ticks)]))
    decl.update(name='S25-N',known_target=False, time=time.time(),commits=commits,binary=binary,
                previous_design=prev['design'],distant_from=decl['distant_from']+[list(ticks)],
                comparisons=methods,history=digest([q.identities(historical=True) for q in banned]),
                reader_versions={p.name:sha(p) for p in sorted(Path(__file__).parent.glob('*.py'))},
                gate='one native fit per family, per-model admission after 51 windows, '
                     'reject without test on nonseparation, no retuning or new draw',
                prefix=dict(decl['prefix'],scope='D-full only'))
    folder.mkdir()
    write(folder/'declaration.json',decl)
    c=seal(folder/'sealed',os.urandom(32),banned,decl)
    new, _=sealed(folder)[1:]
    check_contrasts(new)
    setup(folder,binary,methods)
    return c


def settings(m, proposal, ref):
    q = proposal['stability']
    low, high, worst = map(float,ref['training'].split())
    require(abs(q['high']-high)<1e-12 and abs(q['low']-low)<1e-12
            and q['limiter']==worst, 'independent prediction')
    if m.endswith('full'):
        return
    r = proposal['request']
    if m in ('D-R','A-if'):
        require(proposal['baseline']==3,'restricted family')
        expect=list(map(float,ref['settings'].split()))
        x,y,n,k=map(float,ref['search'].split())
        require(abs(q['initial_low']-x)<1e-12 and abs(q['initial_high']-y)<1e-12 and
                q['proposals']==n and proposal['edits']==k,'search history')
        if m=='D-R':
            require(r['middle_scale']==r['distal_scale']==1 and 'tip' not in r and
                    8600000<=r['resistance']<=86000000 and
                    28666667<=r['shared_resistance']<=86000000,'fixed cable')
            require([1,r['site'],r['length'],0,r.get('middle_contacts',2),r['resistance'],
                     r['shared_resistance'],1,1]==expect,'resistive fit')
        else:
            goal=list(map(int,ref['row0'].split()))[4:8]
            rows=[list(map(int,ref['row'+str(i)].split())) for i in range(8)]
            hit=next((i for i in range(1,8) if rows[i][4:8]==goal),0)
            require(hit==proposal['collision']==int(ref['collision']) and proposal['nominal_starts']==goal
                    and proposal['collision_input']==(rows[hit][:4] if hit else []),'onset test')
            require(all(row[12:16]!=rows[0][12:16] for row in rows[1:]),'unresolved pair')
            require('delays' not in r and [0,*r['unit_links'],*r['synapse_ohms']]==expect and
                    r['synapse_ohms']==[86000000]*4,'unit links')
            require([r['gain'],r['turn_on']]==list(map(float,ref['stem'].split())),'stem correction')
            if not hit:
                require(r['gain']==2.1598832842500046 and r['turn_on']==.019279869369902336,
                        'unnecessary correction')
        return
    require(proposal['baseline']==FAMILIES[m.split('-')[1]],'wrong family')
    if m=='D-eighths':
        require(set(r)==set('length site ticks tip_eighths middle_eighths resistance threshold'.split())
                and r['resistance']==688000000 and 40<=r['ticks'][2]-r['ticks'][1]<=60
                and 2<r['site']<r['length']-2 and r['length']<512,'eighths layout')
        shape=[r[k] for k in ('length','site','tip_eighths','middle_eighths')]
        require(shape==ref['placement'] and proposal['edits']==sum(map(abs,shape[2:]))
                and all(abs(x)<=8 for x in shape[2:]),'eighths displacement')
        actual=[proposal['tip_estimate'],proposal['middle_estimate']]
        require(all(abs(a-b)<1.e-9 and abs(a-c)<=.5 for a,b,c in zip(actual,ref['estimates'],shape[2:]))
                and q['proposals']==ref['steps'] and abs(q['initial_high']-q['initial_low']-ref['initial'])<1.e-10,
                'eighths estimate')
        return
    if m in ('D-policy','A-policy'):
        from .policy430 import check_policy
        return check_policy(m,proposal,ref,settings)
    if m in ('D-fixed','D-displaced'):
        stage=proposal['selected_baseline']
        trial=proposal['structural_trial']
        lo,hi,j=map(float,ref['first']['training'].split())
        require(stage==ref['selected'] and stage in ((9,14,16) if m=='D-fixed' else (9,14,16,18)) and r['resistance']==344000000
                and abs(trial['low']-lo)<1e-12 and abs(trial['high']-hi)<1e-12
                and trial['limiter']==j and proposal['structural_edits']==ref['first']['edits'],
                'fixed stage')
        if stage==18:
            length,site,tip,mid=ref['placement']
            x,y=ref['estimates']
            require(hi-lo<=8.e-10 and trial['limiter'] in (1,2,3,4) and trial['proposals']==1 and
                    q['proposals']==2 and proposal['original_edits']==proposal['structural_edits']
                    and proposal['edits']==min(4,abs(tip))+min(4,abs(mid))
                    and abs(proposal['tip_estimate']-x)<1.e-10
                    and abs(proposal['middle_estimate']-y)<1.e-10,'signed estimate')
            require(set(r)==set('length site ticks tip_quarters middle_quarters resistance threshold'.split())
                    and [r[k] for k in ('length','site','tip_quarters','middle_quarters')]==ref['placement'],
                    'signed layout')
        elif stage==9:
            require(trial==q and proposal['edits']==proposal['structural_edits'],'fixed trial')
            if 'position' in ref:
                settings('D-split',dict(proposal,baseline=9),ref)
            else:
                require(set(r)==set('ticks site length resistance threshold middle_scale distal_scale branch_counts'.split())
                        and r['branch_counts']==[0,4,4,4] and r['middle_scale']==r['distal_scale']==1
                        and [r['site'],r['length']]==ref['unsplit'] and q['proposals']==ref['trials'],
                        'whole fixed groups')
        else:
            require(hi-lo<=8.e-10 and trial['limiter'] in (5,7)
                    and proposal['original_edits']==proposal['structural_edits'],'initial transfer')
            settings('D-transfer' if stage==14 else 'D-translate',dict(proposal,baseline=stage),ref)
        return
    if m=='D-translate':
        import math
        mid=r['middle_moved']
        origin=proposal['initial_length']
        n=proposal['tip_steps']
        direction=r['direction']
        lo,hi=proposal['transfer_min'],proposal['transfer_max']
        v=4*direction*(r['length']-origin)+(r['moved'])
        final=v-4*((n-1)//4)
        check=proposal['corrected']
        require(set(r)==set('ticks site length direction moved middle_moved resistance threshold'.split())
                and r['resistance']==344000000 and direction in (-1,1)
                and 2<r['site']<r['length']-2 and r['length']+(direction>0)<=512
                and 1<=mid<=3 and 1<=r['moved']<=4
                and math.floor(proposal['middle_estimate']+.5)==mid
                and 5<=n<=2048 and math.floor(proposal['tip_estimate']+.5)==n
                and [r[k] for k in ('site','length','direction','moved','middle_moved')]==ref['layout']
                and [origin,n,check]==ref['translation'] and proposal['edits']==4+mid
                and q['proposals']==2+int(check) and isinstance(check,bool)
                and ((not check and v==n) or (check and v!=n and
                     final==max(0,math.floor(lo)+1)==min(4,math.ceil(hi)-1))),
                'translation')
        return
    if m in ('D-transfer','D-half'):
        split=2 if m=='D-half' else 1
        limits=(proposal['transfer_min'],proposal['transfer_max'])
        candidates=[n for n in range(4) if limits[0]<n<limits[1]]
        require(set(r)==set('ticks site length direction moved resistance threshold'.split())
                and r['resistance']==344000000*split and r['direction'] in (-1,1)
                and 2<r['site']<r['length']-2 and r['length']+(r['direction']>0)<=512
                and (split==1 or (r['moved']>=3 and r['moved']%2==1))
                and candidates==[(r['moved']+split-1)//split-1] and proposal['edits']==r['moved']+split
                and q['proposals']==split+int(r['moved']>1)
                and [r[k] for k in ('site','length','direction','moved')]==ref['layout'],
                'joint transfer')
        return
    if m=='D-staged':
        picked=proposal['selected_baseline']
        trial=proposal['structural_trial']
        lo,hi,j=map(float,ref['first']['training'].split())
        steps=proposal['projection_steps']
        require(abs(trial['low']-lo)<1e-12 and abs(trial['high']-hi)<1e-12
                and trial['limiter']==j and proposal['structural_edits']==ref['first']['edits']
                and picked==ref['selected'] and picked in (0,9,12)
                and (picked==9)==(hi-lo>8.e-10) and steps==ref['steps'],'D395 selection')
        if picked==9:
            require(steps==0 and q==trial and proposal['edits']==proposal['structural_edits'],'D395 structural')
            split='position' in ref
            settings('D-split' if split else 'D-S',dict(proposal,baseline=9 if split else 1),ref)
        elif picked==12:
            _,x,y,_=r['ticks']
            require(steps==14 and x-20<y-x and y-x>40 and y+20<=480 and 'branch_counts' not in r,
                    'D395 fallback')
            settings('D-direct',dict(proposal,baseline=12),ref)
        else:
            require('prefix' in proposal and 0<=steps<=14 and 'branch_counts' not in r
                    and proposal['edits']==0,'D395 original fit')
            actual=[1,r['site'],r['length'],r.get('tip',0),r.get('middle_contacts',2),
                    r['resistance'],r.get('shared_resistance',86000000),r['middle_scale'],r['distal_scale']]
            require(actual==list(map(float,ref['settings'].split())),'D395 settings')
        return
    if m=='D-direct':
        require(proposal['paired_contacts'] and not proposal['fallback_step'] and 'tip' not in r and
                r.get('middle_contacts')==1 and r['site']<r['length'] and
                abs(r['middle_scale']-1)<=.020000001 and abs(r['distal_scale']-1)<=.040000001,
                'direct geometry')
    if m=='D-capacity':
        require(40<=r['ticks'][2]-r['ticks'][1]<=60 and r['middle_contacts']==1 and
                'tip' not in r and 'branch_counts' not in r and
                r['resistance']==r['shared_resistance']==86000000 and
                abs(r['middle_scale']-1)<=.02 and abs(r['distal_scale']-1)<=.04 and
                q['proposals']==ref['steps'] and abs(q['initial_high']-q['initial_low']-ref['initial'])<1e-10,
                'D437 capacitances')
    if m=='D-scale':
        x,y,_=map(float,ref['structural'].split())
        require(('tip' in r)!=('shared_resistance' in r) and 'branch_counts' not in r
                and r['resistance']==r.get('shared_resistance',86000000)==86000000
                and r.get('middle_contacts',2) in (1,2)
                and abs(r['middle_scale']-1)<=.020000001 and abs(r['distal_scale']-1)<=.040000001
                and abs(q['initial_low']-x)<1e-12 and abs(q['initial_high']-y)<1e-12
                and q['proposals']==ref.get('trials',1),'D355 scales')
    if m=='D-first':
        chosen=proposal['selected_baseline']
        trial=proposal['structural_trial']
        expect=ref['first']
        lo,hi,j=map(float,expect['training'].split())
        require(abs(trial['low']-lo)<1e-12 and abs(trial['high']-hi)<1e-12
                and trial['limiter']==j and chosen==(9 if hi-lo>8.e-10 else 8)
                and proposal['structural_edits']==int(expect['edits']),'wrong initial branch')
        if chosen==9:
            require(q==trial and proposal['structural_edits']==proposal['edits'],'altered first fit')
            split='position' in ref
            settings('D-split' if split else 'D-S',dict(proposal,baseline=9 if split else 1),ref)
        else:
            require('branch_counts' not in r,'failed transfer retained')
            settings('D-restore',dict(proposal,baseline=8),ref)
        return
    if m=='D-split':
        site,length,dm,dl=map(int,ref['position'].split())
        require(abs(dm)+abs(dl)==1,'one contact transfer')
        x,y,_=map(float,ref['original'].split())
        if dl:
            sizes=[1,3,4,4] if dl>0 else [3,1,4,4]
            positions=[max(length,length+dl),min(length,length+dl),site]
        else:
            sizes=[4,1,3,4] if dm>0 else [4,3,1,4]
            positions=[length,max(site,site+dm),min(site,site+dm)]
        require(r['branch_counts']==sizes and [r['tip'],r['length'],r['site']]==positions and
                r['middle_scale']==r['distal_scale']==1 and r['resistance']==344000000 and
                'shared_resistance' not in r and 'middle_contacts' not in r and
                abs(q['initial_low']-x)<1e-12 and abs(q['initial_high']-y)<1e-12 and
                q['proposals']==1,'D341 contact allocation')
        return
    if m in ('D-pair','D-early','D-restore','D-direct','A-edges','A-route'):
        x,y,n,k=map(float,ref['search'].split())
        require(abs(q['initial_low']-x)<1e-12 and abs(q['initial_high']-y)<1e-12 and
                q['proposals']==n and proposal['edits']==k,'C20R training history')
        if m in ('D-pair','D-early','D-restore','D-direct'):
            step,paired,offset,error=map(float,ref['branch'].split())
            require(proposal['fallback_step']==step and proposal['paired_contacts']==bool(paired)
                    and proposal['isolated_offset_ticks']==offset
                    and proposal['isolated_timing_ok']==(abs(offset)<=2)
                    and abs(proposal['isolated_amplitude_error']-error)<1e-12,'paired response')
        else:
            hit,*info=map(int,ref['collision'].split())
            require(proposal['collision']==hit and proposal['nominal_starts']==info[:4] and
                    proposal['collision_input']==(info[4:] if hit else []) and
                    [r['gain'],r['turn_on']]==list(map(float,ref['stem'].split())) and
                    r['synapse_ohms']==[86000000]*4 and 'delays' not in r and
                    [0,*r['unit_links'],*r['synapse_ohms']]==list(map(float,ref['settings'].split())),
                    'joint stem and unit paths')
            return
    if m in ('D-tip','A-joint','A-coupled'):
        x,y,n,k=map(float,ref['search'].split())
        require(abs(q['initial_low']-x)<1e-12 and abs(q['initial_high']-y)<1e-12 and
                q['proposals']==n and proposal['edits']==k and 0<=k<=n<=1,'one correction')
        if m in ('A-joint','A-coupled'):
            require(r['synapse_ohms']==[86000000]*4,'unexpected synapse tuning')
    if m in ('D-gap','D-tip'):
        require(proposal['fallback_step']==int(ref['step']) and
                proposal['isolated_offset_ticks']==int(ref['offset']) and
                proposal['isolated_timing_ok']==(abs(int(ref['offset']))<=2) and
                abs(proposal['isolated_amplitude_error'])<=1e-5,'projection fallback')
    if m=='A-sync':
        require(proposal['edits']==0 and q['proposals']==0 and
                r['synapse_ohms']==[86000000]*4,'unexpected synchronisation edit')
    if m.startswith('D-'):
        actual = [1,r['site'],r['length'],r.get('tip',0),r.get('middle_contacts',2),
                  r['resistance'],r.get('shared_resistance',86000000),r['middle_scale'],r['distal_scale']]
        if m=='D-S':
            require(actual[-4:]==[86000000,86000000,1,1],'unexpected synapse or cable tuning')
    else:
        require('delays' not in r and r['gain']==2.1598832842500046
                and r['turn_on']==.019279869369902336, 'stem parameter changed')
        actual=[0,*r['unit_links'],*r['synapse_ohms']]
        if m=='A-S':
            require(actual[-4:]==[86000000]*4,'unexpected synapse tuning')
    require(actual==list(map(float,ref['settings'].split())),'unexpected fit')


def check_run(folder, m, phase, admission=None):
    run=folder/m/(m+'-'+phase)
    job_file=run.with_suffix('.json')
    params=read(job_file)
    require(params==job(folder,m,phase,admission),'wrong task or model')
    before, after=read(run/'initial.json'),properties(run)
    usage=read(run/'usage.json')
    require(usage['task']==sha(job_file) and usage['initial']==sha(run/'initial.json')
            and usage['parameters']==sha(run/'Parameters_00.xml') and usage['code']==0
            and usage['node']==params['node'] and usage['binary']==params['binary']
            and usage['wall']<=params['limit']+2,'unverified project')
    minimum=read(folder/'experiment.json')['start'] if phase=='train' else admission['released']
    require(usage['start']>=minimum-10,'premature access')
    component = 'NNeuronAxoneTimeLearner' if m.startswith('A') else 'NNeuronTimeLearnerBranch'
    for b in (before,after):
        require(b['PacketBaseline']==str(params['baseline']) and b['PacketMode']=='1'
                and b['PacketRobustness']=='1' and b['component']==component,'wrong settings')
        for key in ('Target','Calibration','Inputs'):
            require(json.loads(b['Packet'+key])==params[key.lower()],'wrong inputs')
    require(before['PacketModel']==params['model'] and before['IsNeedToTrain']==str(int(params['train']))
            and after['IsNeedToTrain']=='0','bad activation')
    return run,job_file,usage,after


def check_pair(run, usage, evidence, target):
    import gzip, struct
    from hashlib import sha256
    from .packet_project_reader import WINDOW, ROW, COUNT
    from .common_temporal_comparison import Trace
    meta,=usage['raw']
    raw=gzip.open(run/'raw'/(meta['name']+'.gz'),'rb').read()
    require(len(raw)==meta['bytes'] and sha256(raw).hexdigest()==meta['sha'],'two-window hash')
    header,raw=raw.split(b'\n',1)
    info=json.loads(header)
    require(info['frequency']==20000 and info['samples']==COUNT
            and info['request']==evidence['request'],'failed training header')
    size=WINDOW.size+ROW.size*COUNT
    require(len(raw)==2*size,'missing pair')
    limiter=evidence['stability']['limiter']
    control=([target]+training_controls(target.ticks))[limiter]
    xy=[]
    for i, t in enumerate([target,control]):
        pos=i*size
        stage,index,level,*isi=WINDOW.unpack_from(raw,pos)
        require((stage,index,level)==(0,i,.99),'wrong pair')
        clock,source,output,v,levels=zip(*ROW.iter_unpack(raw[pos+WINDOW.size:pos+size]))
        require(all(x==level for x in levels),'modified threshold')
        graph=info['revision']
        tr=Trace(i,digest(usage),digest([usage,i]),graph,level,tuple(isi),clock,source,output,v)
        obs=measure(tr,t,graph,level)
        require(not obs['spikes'],'unexpected pulse')
        xy.append(obs)
    hi=xy[0]['after']
    lo=max(xy[1]['before'],xy[1]['after']) if limiter else xy[0]['before']
    require(abs(hi-evidence['stability']['high'])<1e-10
            and abs(lo-evidence['stability']['low'])<1e-10 and hi-lo<=8e-10,'native failure not reproduced')
    return dict(control=control.ticks,high=hi,low=lo,gap=hi-lo)


def training(folder,m):
    c,d,h=sealed(folder)
    run,path,use,after=check_run(folder,m,'train')
    ref=read(folder/'prediction.json')[m]
    ev=json.loads(after.get('PacketEvidence') or '{}')
    report=dict(variant=m,windows=int(after['PacketWindows']),error=after['PacketError'],
                wall=use['wall'],cpu=use['cpu'],evidence=ev)
    if m.startswith('A') and ev:
        edges=ev['first_edges']
        require(len(edges)==7 and edges[1]==edges[0] and len(edges[0])==4,'stem output')
        if m in ('A-joint','A-coupled') or (m=='A-policy' and ev['policy_source']==8) or (m in ('A-edges','A-route') and not ev['collision']):
            delta=[a-(40+edges[0][3]-b) for a,b in zip(ev['request']['unit_links'],edges[0])]
            require(len(delta)==4 and delta[0]==delta[3]==0 and max(map(abs,delta))<=1 and
                    delta[1]*delta[2]>=0 and bool(ev['edits'])==any(delta),'joint edit')
        if m=='A-sync':
            require(ev['request']['unit_links']==[40+edges[0][3]-x for x in edges[0]],
                    'not synchronous')
        for k,size in enumerate(ev['request']['unit_links']):
            require(edges[3+k]==[x+size+40 for x in edges[0]],'link transfer')
    if report['error']:
        require(after['PacketPhase']=='Failed' and not after['PacketModel'] and 'refused' in ref,
                'unexpected failure')
        if ref['refused']=='training gap':
            require(report['windows']==2 and report['error']=='packet_training_gap','wrong failure stage')
            settings(m,ev,ref)
            report['pair']=check_pair(run,use,ev,d.target)
        else:
            require(report['error']==ref['refused'] and report['windows']==0 and not use['raw'],
                    'unexpected construction error')
        return report
    require('refused' not in ref,'undetected refusal')
    rows,model,source,graph=observation(run,path)
    settings(m,model,ref)
    if m.split('-')[1]!='full':
        require(ev['request']==model['request'] and ev['separated'],'missing fit')
    low=model['stability']['low']
    require(abs(model['late_max']-model['stability']['high'])<1e-10,'native peak')
    proof=calibrate(d,c['design'],h,source,graph,rows[:17],rows[17:34],rows[34:],
                    reference_threshold=.99,training_floor=low)
    require(proof['threshold']==model['threshold'] and
            proof['lower']==max(model['early_max'],model['foil_max'],low)
            and proof['upper']==model['late_max'],'threshold check')
    if 'accepted' in ref:
        require(abs(float(ref['accepted'])-model['threshold'])<1e-10,'control calibration')
    report.update(model=after['PacketModel'],proof=proof,sha=digest(proof))
    return report


def release(folder,m):
    report=training(folder,m)
    if not report['error']:
        report['released']=time.time()
    write(folder/m/'training.json', report)
    if not report['error']:
        for phase in PHASES:
            write(folder/m/(m+'-'+phase+'.json'),job(folder,m,phase,report))
    return report['error'] or 'admitted'


def score(folder,m):
    c,d,h=sealed(folder)
    a=read(folder/m/'training.json')
    require(not a['error'],'not admitted')
    traces=[]
    costs=[]
    for phase in PHASES:
        run,path,usage,_=check_run(folder,m,phase,a)
        rows,_,_,graph=observation(run,path)
        require(graph==a['proof']['graph'],'graph changed')
        costs.append({k:usage[k] for k in ('cpu','wall','node','start')})
        if phase=='cold':
            cold,=rows
        else:
            traces.extend(rows)
    q=evaluate(d,c['design'],h,a['proof'],a['sha'],traces,cold)
    require(q['cold_equal'],'cold repeat')
    q['costs']=costs
    q['classified']=[dict(ticks=p.ticks,kind=contrast_group(d.target,p),spikes=z['spikes'],
                          peak=max(z['before'],z['after'])) for p,z in zip(d.test,q['observed'])]
    return q
