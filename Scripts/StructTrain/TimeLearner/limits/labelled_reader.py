"""Independent v4 measurement, confirmation and repeat checks for a development fit."""
from hashlib import sha256
import gzip
import json
import math
from pathlib import Path
import struct
import sys
if __name__ == '__main__':
    sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.common_temporal_allocation import labelled_controls
from TimeLearner.common_temporal_comparison import require, valid_id, packet
from TimeLearner.packet_project_worker import sha, properties
from TimeLearner.limits.protocol import classify, fixed, score, YES, NO, WIDTH
from TimeLearner.limits.history_panel import history_panel,history_requests,point

HEADER = struct.Struct('>ii5d')
SAMPLE = struct.Struct('>5d')
N = 1600


def design(job):
    spec = job['calibration']
    if 'continuation' in spec:
        panel=dict(spec)
        ext=panel.pop('continuation')
        study=ext['version']==2
        past=ext['version']==3
        prior=design(dict(job,baseline=1,calibration=panel))
        if past:
            require(ext['mode'] in ('threshold','history','historyRC') and
                    type(ext['penalty']) is int and 1<=ext['penalty']<=8 and
                    ext['fragments']==history_panel(prior[0]),'history design')
        if study:
            width,rank=ext['scope'],ext['rank']
            require(type(width) is int and type(rank) is int and width in (1,2,4)
                    and 0<=rank<=4-width and rank%width==0 and
                    (ext['mode'] in ('fixed','joint') or (ext['mode'] in ('structure','single') and width==4)),
                    'comparison design')
        require(set(ext)=={'version','mode','model','source'}|({'scope','rank'} if study else
                {'fragments','penalty'} if past else set())
                and (study or past or ext['version']==1 and ext['mode'] in ('zero','R','C','RC'))
                and json.loads(ext['source'])==panel and
                ext['model']['baseline']==1 and ext['model']['label_version']==panel['version'] and
                job['baseline']==2 and ext['model']['separated'] is True and
                valid_id(ext['model']['sha256']),'invalid origin')
        return prior
    if 'topology' in spec:
        require(job['method']=='D' and job['baseline']==1 and spec['version']==3 and
                spec['topology'] in ('soma','fork'),'topology setting')
    if spec.get('version')==3:
        rows = spec['rows']
        if 'threshold_rule' in spec:
            require(spec['threshold_rule']=='groups' and spec['rule']=='tolerant','threshold rule')
        if 'approximation' in spec:
            require(spec['approximation'] in ('few_false','few_missed','balanced') and
                    'threshold_rule' not in spec and job['baseline']==1, 'approximate mode')
        if 'contact_search' in spec:
            require(spec['contact_search']=='paired' and job['method']=='D' and
                    job['baseline']==1 and spec['plastic'], 'contact search')
        if 'path_search' in spec:
            require(spec['path_search'] in ('lengths','stem') and job['method']=='A' and
                    job['baseline']==1 and spec['plastic'], 'path search')
        if 'shape_level' in spec:
            require(type(spec['shape_level']) is int and spec['shape_level'] in (2,3,4,5)
                    and job['method']=='D' and job['baseline']==1 and spec['plastic'] and 'topology' not in spec,
                    'shape family')
        require(job['target']==[] and set(spec)-{'topology','threshold_rule','approximation',
                                                 'contact_search','path_search','shape_level'}
                =={'version','plastic','rule','rows'}
                and type(spec['plastic']) is bool and spec['rule'] in ('exact','tolerant')
                and 3<=len(rows)<=32,'presentation schema')
        n = sum(r['role']=='train' for r in rows)
        require(2<=n<=20 and n<len(rows) and len({fixed(r['ticks']) for r in rows})==len(rows)
                and {r['label'] for r in rows[:n]}=={YES,NO},'presentation training')
        require(all(set(r)=={'ticks','role','label'} and r['label'] in (YES,NO) and
                r['role']==('train' if i<n else 'calibration') for i,r in enumerate(rows)),'roles')
        return rows,[]
    require(set(spec)-{'training','stem','first_contact','fixed_geometry'}=={'version','rule','rows'} and spec['version']==2 and
            1<=len(spec['rows'])<=64, 'calibration schema')
    if 'fixed_geometry' in spec:
        require(spec['fixed_geometry'] is True and not {'first_contact','stem'}.intersection(spec),
                'fixed control settings')
    if 'first_contact' in spec:
        require(job['method']=='D' and spec['first_contact'] is True,'distal contact option')
    if 'stem' in spec:
        stem = spec['stem']
        require(job['method']=='A' and set(stem)=={'gain','turn_on'} and
                1.6<=stem['gain']<=2.4 and .016<=stem['turn_on']<=.024,'stem override')
    planned, skipped = labelled_controls(job['target'],spec['rule'])
    rows = [dict(ticks=list(x),label=y,role='train') for x,y in planned]
    seen = {x for x,_ in planned}
    if 'training' in spec:
        extra = spec['training']
        require(isinstance(extra,list) and 1<=len(extra)<=32,'additional training size')
        for x in extra:
            t = tuple(x)
            label = classify(job['target'],t,spec['rule'])[1]
            require(t not in seen and label in (YES,NO),'duplicate or ungraded training case')
            rows.append(dict(ticks=list(t),label=label,role='train'))
            seen.add(t)
    for r in spec['rows']:
        t = tuple(r['ticks'])
        expected = classify(job['target'],t,spec['rule'])[1]
        require(t not in seen and expected in (YES,NO) and r['label']==expected and
                set(r)=={'label','ticks'}, 'calibration leak or class')
        rows.append(dict(ticks=list(t),label=expected,role='calibration'))
        seen.add(t)
    return rows, [dict(ticks=list(x),reason=y) for x,y in skipped]


def study_requests(q,method,ext,epochs):
    # Reconstruct the same proposal order from observations, outside PulseLib.
    axon=method=='A'
    mode=ext['mode']
    rank,width=ext['rank'],ext['scope']
    def options(dr,dc):
        trial=dict(q)
        tied=[rank<=(i if axon else 3-i)<rank+width for i in range(4)]
        if dr:
            trial['synapse_ohms' if axon else 'contact_ohms']=[86e6*(1+.01*dr*x) for x in tied]
        if dc:
            trial['receiver_scales']=[1+.01*dc*x for x in tied]
        return trial
    def winner(n):
        return max(epochs[:n],key=lambda r:r['score'])
    def displace(origin,path,delta):
        trial=dict(origin)
        if axon:
            v=list(origin['unit_links'])
            v[path]+=delta
            if not v[path-1]>v[path]>v[path+1]:
                return None
            trial['unit_links']=v
        else:
            key='length' if path==1 else 'site'
            trial[key]+=delta
            if not 1<trial['site']<trial['length']<trial['tip']:
                return None
        return trial
    def coordinate(epoch):
        t=epoch['observations']
        pos=min((r['late'],i) for i,r in enumerate(t) if r['label']==YES)[1]
        neg=max(range(len(t)),key=lambda i:t[i]['early'] if t[i]['label']==YES else
                max(t[i]['early'],t[i]['late'],t[i]['tail']))
        d=[t[neg]['source'][k]-t[pos]['source'][k] for k in (1,2)]
        path=1 if abs(d[0])>abs(d[1]) else 2
        return path,1 if d[path-1]>0 else -1
    expected=[q]
    if mode=='single':
        path,step=coordinate(epochs[0])
        proposal=displace(q,path,step) or displace(q,path,-step)
        if proposal:
            expected.append(proposal)
    elif mode=='structure':
        priority=coordinate(epochs[0])[0]
        for path in [priority,3-priority]:
            base=winner(len(expected))['request']
            for step in [-1,1]:
                proposal=displace(base,path,step)
                if proposal:
                    expected.append(proposal)
    else:
        require(len(epochs)>=4,'missing electrical probes')
        sign=-1 if epochs[1]['score']>=epochs[2]['score'] else 1
        expected.extend([options(0,-1),options(0,1),options(-1,sign)])
        if mode=='joint':
            best=winner(4)
            path,step=coordinate(best)
            proposal=displace(best['request'],path,step) or displace(best['request'],path,-step)
            if proposal:
                expected.append(proposal)
        else:
            expected.append(options(-1,0))
    return expected


def analyse(data, expected, level):
    t = expected['ticks']
    source = {x+k for x in t for k in range(WIDTH)}
    values, events = [], []
    previous = 0
    for i,(clock,x,y,v,h) in enumerate(SAMPLE.iter_unpack(data)):
        require(abs(clock-i/20000)<=2e-12 and x==int(i in source) and y in (0.,1.)
                and math.isfinite(v) and h==level,'corrupt measurement')
        if y and not previous:
            events.append(i)
        previous = y
        values.append(v)
    require(len(values)==N,'incomplete signal')
    return dict(early=max(values[:520]),late=max(values[520:1021]),tail=max(values[1021:]),
                spikes=events,sha=sha256(data).hexdigest())


def bounds(rows, observations):
    forbidden = []
    late = []
    for i,(r,o) in enumerate(zip(rows,observations)):
        if r['label']==YES:
            forbidden.append(o['early'])
            late.append((o['late'],i))
        else:
            forbidden.append(max(o['early'],o['late'],o['tail']))
    high, j = min(late)
    low = max(forbidden)
    return dict(low=low,high=high,upper_row=j,lower_row=forbidden.index(low),
                positive=len(late),negative=len(rows)-len(late))


def operating_point(rows, traces, priority):
    peaks = [[v['early'], v['late'] if r['label']==YES else max(v['late'],v['tail'])]
             for r,v in zip(rows,traces)]
    levels = sorted({0.,1.} | {v for pair in peaks for v in pair if 0 < v < 1})
    pos = sum(r['label']==YES for r in rows)
    neg = len(rows)-pos
    candidates = []
    for lo,hi in zip(levels,levels[1:]):
        theta = (lo+hi)*.5
        if not lo < theta < hi:
            theta = hi
        if theta >= 1:
            continue
        a = sum(r['label']==YES and not e < theta <= l for r,(e,l) in zip(rows,peaks))
        b = sum(r['label']==NO and max(pair)>=theta for r,pair in zip(rows,peaks))
        p,n = a*neg,b*pos
        first = dict(few_false=n,few_missed=p,balanced=max(p,n))[priority]
        candidates.append((first,p+n,lo-hi,theta,a,b))
    return peaks,min(candidates)[3:]


def verify_shape_search(epochs, rows, spec, stats):
    level = spec['shape_level']
    start = next((i for i,e in enumerate(epochs) if e['purpose'].startswith('shape-')), len(epochs))
    prior = epochs[:start]
    require(0<start<=6+3*int('contact_search' in spec) and stats['shape_level']==level,
            'shape budget or family')
    if 'contact_search' in spec:
        verify_contact_search(prior, rows)
    parent = max(range(start),key=lambda j:prior[j]['score'])
    q = prior[parent]['request']
    require(parent==stats['parent'] and all('topology' not in e['request'] and
            'extra_contact' not in e['request'] for e in prior), 'shape parent')
    tip,site,length = q['tip'],q['site'],q['length']
    expected = []
    for step,kind in [(-1,'shorten'),(1,'extend')]:
        if length<tip+step<=512:
            expected.append(('shape-'+kind,dict(q,tip=tip+step)))
    if level>=3:
        expected.append(('shape-fork',dict(q,topology='fork')))
    if level>=4:
        expected.append(('shape-soma',dict(q,topology='soma')))
    if level>=5:
        expected.append(('shape-same',dict(q,extra_contact=site)))
        other = site+1 if site+1<length else site-1
        if 1<other<length:
            expected.append(('shape-apart',dict(q,extra_contact=other)))
    require(expected==[(e['purpose'],e['request']) for e in epochs[start:]],'unexpected shape probe')


def verify_path_search(epochs, rows, mode):
    first = 2 if len(epochs)>1 and epochs[1]['purpose']=='arrival' else 1
    require(epochs[0]['purpose']=='initial', 'path start')
    best = max(epochs[:first],key=lambda e:e['score'])
    def trial(q, purpose):
        nonlocal first,best
        require(first<len(epochs) and epochs[first]['request']==q and epochs[first]['purpose']==purpose,
                'wrong terminal or stem probe')
        if epochs[first]['score']>best['score']:
            best = epochs[first]
        first += 1
    if best['score']<=0.:
        obs = best['observations']
        b = bounds(rows,obs)
        p = obs[b['upper_row']]['arrivals']
        n = obs[b['lower_row']]['arrivals']
        parent = best['request']
        links = parent['unit_links'].copy()
        if rows[b['lower_row']]['label']==NO:
            for i in [2,1]:
                d = n[i][i]-n[3][-1]-p[i][i]+p[3][-1]
                updated = links[i]+((d>0)-(d<0))
                if d and links[i-1]>updated>links[i+1]:
                    links[i]=updated
                    trial(dict(parent,unit_links=links.copy()),'terminal-contrast')
                    if best['score']>0.:
                        break
        if mode=='stem' and best['score']<=0.:
            base = best['request']
            trial(dict(base,turn_on=.02),'stem-threshold')
            if best['score']<=0.:
                trial(dict(base,gain=2.),'stem-gain')
    require(first==len(epochs),'unplanned path probe')


def verify_contact_search(epochs, rows):
    from TimeLearner.limits.threshold_groups import rule
    start = next((i for i,e in enumerate(epochs) if e['purpose'].startswith('contact-')), len(epochs))
    require(1<=start<=6, 'unbounded initial search')
    prior = epochs[:start]
    base = max(prior, key=lambda x:x['score'])
    parent = base['request']
    obs = base['observations']
    b = bounds(rows,obs)
    robust = b['low']<b['high'] and rule([{**x,**y} for x,y in zip(rows,obs)],
                                           b['low'],b['high'])['state']=='adjusted'
    if robust or rows[b['lower_row']]['label']!=NO:
        require(start==len(epochs),'unnecessary contact change')
        return
    accept = sorted((o for o in obs if o['label']==YES),key=lambda o:o['late'])
    reject = sorted((o for o in obs if o['label']==NO),
                    key=lambda o:-max(o['late'],o['early'],o['tail']))
    def lag(row,k):
        return row['source'][-1]-row['source'][k]
    signs = []
    conflict = False
    for k in (1,2):
        contrasts = [lag(accept[min(i,len(accept)-1)],k)-lag(reject[min(i,len(reject)-1)],k)
                     for i in range(2)]
        conflict |= contrasts[0]*contrasts[1]<0
        contrasts += [lag(p,k)-lag(reject[0],k) for p in accept]
        d = next((x for x in contrasts if x),0)
        signs.append((d>0)-(d<0))
    def valid(q):
        return 512>=q['tip']>q['length']>q['site']>1
    proposals = []
    seen = [x['request'] for x in prior]
    def propose(q,kind):
        if valid(q) and q not in seen:
            proposals.append(('contact-'+kind,q))
            seen.append(q)
    one = dict(parent,length=parent['length']+signs[0])
    two = dict(parent,site=parent['site']+signs[1])
    propose(one,'length')
    propose(two,'site')
    if all(signs) and valid(one) and valid(two) and (conflict or any(
            x['score']>base['score'] for x in epochs[start:start+len(proposals)])):
        propose(dict(one,site=two['site']),'conflict' if conflict else 'pair')
    require(proposals==[(e['purpose'],e['request']) for e in epochs[start:]],'contact order or geometry')


def verify(folder, *, allow_approximate=False):
    task = folder/'job.json'
    job = json.loads(task.read_bytes())
    require(job['train'] and not job['model'] and not job['inputs'] and job['robust']
            and job['baseline'] in (1,2), 'training job')
    root = folder/'project'
    use = json.loads((root/'usage.json').read_bytes())
    before = json.loads((root/'initial.json').read_bytes())
    after = properties(root)
    require(use['task']==sha(task) and use['code']==0 and job['node']==use['node'] and
            job['binary']==use['binary'] and use['parameters']==sha(root/'Parameters_00.xml')
            and use['initial']==sha(root/'initial.json'), 'project integrity')
    component = {'A':'NNeuronAxoneTimeLearner','D':'NNeuronTimeLearnerBranch'}[job['method']]
    held = job.get('hold_request',False)
    if held:
        require(job['method']=='D' and before['CalculateMode']==after['CalculateMode']=='1','held request')
    for p,flag in ((before,'1'),(after,'1' if held else '0')):
        require(p['IsNeedToTrain']==flag and p['component']==component and p['PacketMode']=='1'
                and p['PacketRobustness']=='1' and p['PacketBaseline']==str(job['baseline']),
                'component or request')
        for field in ('Target','Calibration','Inputs'):
            require(json.loads(p['Packet'+field])==job[field.lower()],'project panel')
    success = after['PacketPhase']=='Done'
    require(not before['PacketModel'] and (not after['PacketError'] and after['PacketModel']
            if success else after['PacketPhase']=='Failed' and after['PacketError']=='packet_training_gap'
            and not after['PacketModel']), 'unexpected training status')
    evidence = json.loads(after['PacketEvidence'])
    spec = job['calibration']
    require(evidence['stability'].get('additional_training',0)==len(spec.get('training',[]))
            and evidence['stability'].get('custom_stem',False)==('stem' in spec),'options mismatch')
    if 'stem' in spec:
        require(all(evidence['request'][k]==v for k,v in spec['stem'].items()),'stem changed')
    presented = spec['version']==3
    if 'shape_level' not in spec:
        require(evidence['request'].get('topology')==spec.get('topology') and
                'extra_contact' not in evidence['request'],'topology binding')
    require(evidence['stability'].get('first_contact',False)==
            (job['method']=='D' if presented else 'first_contact' in spec),'distal contact binding')
    require(evidence['stability'].get('fixed_geometry',False)==
            (not spec['plastic'] if presented else 'fixed_geometry' in spec),'frozen geometry binding')
    if 'fixed_geometry' in spec and job['baseline']==1:
        require(evidence['edits']==evidence['stability']['proposals']==0,'fixed geometry was changed')
    inherited = evidence['stability'].get('inherited_tip')
    if 'inherited_tip' in evidence['stability']:
        require('first_contact' in spec and type(inherited) is int and 1 < inherited <= 512,
                'unexpected inherited contact')
    if 'first_contact' in spec:
        r = evidence['request']
        origin = inherited if inherited is not None else 1 + (job['target'][3]-job['target'][0]+2)//4
        require(r['length'] < r['tip'] <= 512 and abs(r['tip']-origin)<=3 and
                'shared_resistance' not in r,'distal contact placement')
    require(evidence['label_version']==spec['version'] and evidence['baseline']==job['baseline']
            and valid_id(evidence['binding']) and
            evidence['request']['ticks' if job['method']=='D' else 'center']==
            ([20,187,353,520] if presented else job['target']),
            'wrong proposal')
    if success:
        model = json.loads(after['PacketModel'])
        require(valid_id(model['sha256']) and all(model[k]==v for k,v in evidence.items()),
                'measurement and model differ')
    raw, = use['raw']
    with gzip.open(root/'raw'/(raw['name']+'.gz')) as f:
        content = f.read()
    require(len(content)==raw['bytes'] and sha256(content).hexdigest()==raw['sha'],'raw digest')
    header, data = content.split(b'\n',1)
    info = json.loads(header)
    rows, skipped = design(job)
    require(info['version']==4 and info['samples']==N and info['frequency']==20000 and
            info['request']==evidence['request'] and valid_id(info['revision']) and
            info['examples']==rows and info['skipped']==skipped,'v4 header')
    count = len(rows)
    approx = spec.get('approximation')
    require(not approx or (allow_approximate and success), 'no strict admission for approximate fit')
    windows = (3 if success else 1)*count
    size = HEADER.size+SAMPLE.size*N
    require(len(data)==size*windows and int(after['PacketWindows'])==windows,'window count')
    traces = []
    for i in range(windows):
        mode, k, level, *isi = HEADER.unpack_from(data,i*size)
        require((mode,k)==divmod(i,count) and level==(.99 if mode==0 else model['threshold'])
                and tuple(isi)==packet(tuple(rows[k]['ticks'])).isi,'stage or intervals')
        o = analyse(data[i*size+HEADER.size:(i+1)*size],rows[k],level)
        if mode==0:
            require(not o['spikes'],'unexpected reset during measurement')
        else:
            require((approx or score(rows[k]['label'],520,o['spikes'])['correct']) and
                    model['confirmed_events'][k]==o['spikes'],'working threshold')
            if mode==2:
                require(o==traces[count+k],'non-deterministic repeat')
        traces.append(o)
    n = sum(r['role']=='train' for r in rows)
    past=spec.get('continuation',{}).get('version')==3
    if presented or 'continuation' in spec:
        epochs = evidence['passes']
        budget = (6 if job['method']=='D' else 4) + (2 if job['baseline']==2 else 0)
        if 'path_search' in spec:
            require('continuation' not in spec and evidence['stability']['path_search']==spec['path_search'],
                    'path policy')
            budget += 2 if spec['path_search']=='stem' else 0
            verify_path_search(epochs, rows[:n], spec['path_search'])
        if 'shape_level' in spec:
            require('continuation' not in spec,'shape continuation')
            budget += 6+3*int('contact_search' in spec)
            verify_shape_search(epochs,rows[:n],spec,evidence['stability'])
        elif 'contact_search' in spec and 'continuation' not in spec:
            budget += 3
            verify_contact_search(epochs, rows[:n])
        if 'continuation' in spec:
            ext=spec['continuation']
            q=ext['model']['request']
            require(evidence['origin']==ext['model']['sha256'] and evidence['adjust']==ext['mode']
                    and epochs[0]['purpose']=='restored' and epochs[0]['request']==q,'parent model')
            expected=[q]
            if ext['version']==2:
                expected=study_requests(q,job['method'],ext,epochs)
            if past:
                expected,chosen=history_requests(q,job['method'],ext,epochs,rows[:n],bounds)
            for dc in {'zero':[],'R':[0],'C':[-1,1],'RC':[-1,1]}.get(ext['mode'],[]):
                r=dict(q)
                num=4 if job['method']=='A' or 'tip' in q else 3
                if 'R' in ext['mode']:
                    r['synapse_ohms' if job['method']=='A' else 'contact_ohms']=[86e6*.99]*num
                if dc:
                    r['receiver_scales']=[1+.01*dc]*num
                expected.append(r)
            require([e['request'] for e in epochs]==expected,'continuation geometry or parameters')
            budget=len(expected)
        require(1<=len(epochs)<=budget and evidence['presentations']==n*len(epochs) and
                ('continuation' in spec or spec['plastic'] or len(epochs)==1),'presentation budget')
        for epoch in epochs:
            if 'shape_level' not in spec:
                require(epoch['request'].get('topology')==spec.get('topology') and
                        'extra_contact' not in epoch['request'],'topology changed during search')
            observations = epoch['observations']
            require(len(observations)==n and all(o['source']==r['ticks'] and o['label']==r['label']
                    for o,r in zip(observations,rows[:n])),'measurements include foreign examples')
            b0 = bounds(rows[:n],observations)
            require(abs(epoch['score']-(b0['high']-b0['low'])/(b0['high']+b0['low']))<1e-12,
                    'presentation score')
        selected = chosen if past else max(range(len(epochs)),key=lambda i:epochs[i]['score'])
        require(evidence['selected']==selected and evidence['request']==epochs[selected]['request']
                and all(abs(x[key]-y[key])<1e-11 for x,y in zip(epochs[selected]['observations'],traces[:n])
                        for key in ('early','late','tail')),'presentation selection or measurement')
    b = bounds(rows,traces[:count])
    train = bounds(rows[:n],traces[:n])
    require(all(abs(train[k]-evidence['stability'][k])<1e-10 for k in ('low','high')),
            'prediction mismatch')
    require(b==evidence['bounds'] and (b['low']<b['high'])==evidence['separated']
            and (approx or success==evidence['separated']) and
            bool(approx)==('approximate_peaks' in evidence),
            'incorrect bounds')
    if success:
        theta=point(b['low'],b['high'],epochs[selected]['fragments'],ext['penalty'],True)[2] if past else (b['low']+b['high'])*.5
        if 'threshold_rule' in spec:
            from TimeLearner.limits.threshold_groups import rule
            require(presented and not past, 'unexpected grouped threshold')
            training = [dict(**r, **o) for r,o in zip(rows[:n],traces[:n])]
            theta = rule(training, b['low'], b['high'])['theta']
        if approx:
            peaks,(theta,a,bad) = operating_point(rows,traces[:count],approx)
            require(peaks==evidence['approximate_peaks'] and a==evidence['positive_errors']
                    and bad==evidence['negative_errors'], 'approximate choice')
        require(0<model['threshold']<1 and model['threshold']==theta,
                'wrong threshold')
    # Only the verifier has this post-training assignment. The project and
    # the worker never receive a target in version 3.
    target = job['target']
    if presented and (folder/'assessment.json').is_file():
        assigned = json.loads((folder/'assessment.json').read_bytes())
        target = list(fixed(assigned['target']))
        require(assigned['training']==sha(task) and assigned['parameters']==use['parameters'] and
                all(classify(target,r['ticks'],spec['rule'])[1]==r['label'] for r in rows),
                'external assignment or class mismatch')
    return dict(name=folder.name,method=job['method'],target=target,rule=job['calibration']['rule'],
                family=job['baseline'],success=success,measurement=b,train=train,
                weak=rows[b['upper_row']]['ticks'],limiter=rows[b['lower_row']]['ticks'],
                threshold=model['threshold'] if success else None,windows=windows,skipped=len(skipped),
                binary=job['binary'],signal=raw['sha'],model=model['sha256'] if success else None,
                node=job['node'],wall=use['wall'],observations=[dict(**r,**o)
                    for r,o in zip(rows,traces[:count])])


if __name__=='__main__':
    for argument in sys.argv[1:]:
        print(json.dumps(verify(Path(argument)),allow_nan=False,sort_keys=True))
