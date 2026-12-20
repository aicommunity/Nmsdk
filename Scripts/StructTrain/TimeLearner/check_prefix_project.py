"""Audit D319 controls in a frozen development project. Not an admission reader."""
import gzip
from hashlib import sha256
import json
import math
from pathlib import Path
import sys
from .packet_project_reader import COUNT, ROW, WINDOW, read
from .packet_project_worker import sha, properties
from .common_temporal_comparison import require, valid_id


def check(folder, previous):
    """Use a previously opened C11 project as the immutable reference."""
    folder, previous = Path(folder), Path(previous)
    task = folder.with_suffix('.json')
    job = read(task)
    ref = read(previous/'projects/D-cold.json')
    manifest = read(previous/'manifest.json')
    require(sha(previous/'projects/D-cold.json') == manifest['projects/D-cold.json'],
            'reference hash')
    use = read(folder/'usage.json')
    initial = read(folder/'initial.json')
    final = properties(folder)
    require(job['phase'] == 'diagnostic' and job['method'] == 'D' and
            job['robust'] and not job['train'] and use['code'] == 0 and
            use['task'] == sha(task) and use['node'] == job['node'] and
            use['binary'] == job['binary'] and valid_id(job['binary']) and
            use['initial'] == sha(folder/'initial.json') and
            use['parameters'] == sha(folder/'Parameters_00.xml'), 'run')
    window=bool(job.get('prefix_window'))
    cases = [[20,152,236,520], [20,152,236], [20,152,236,540],
             [19,151,235,519], [21,153,237,521], [20,138,235,520]]
    rows = [t if i in (0,5) else {'branch_probe': t} for i,t in enumerate(cases)]
    require(job['inputs'] == rows, 'diagnostic design')
    for s in (initial,final):
        if window:require(s['PacketPrefixWindow']=='1','window disabled')
        require(s['component'] == 'NNeuronTimeLearnerBranch' and
                s['PacketMode'] == s['PacketRobustness'] == '1' and
                s['IsNeedToTrain'] == '0' and
                s['PacketModel'] == job['model'] == ref['model'] and
                json.loads(s['PacketTarget']) == job['target'] == ref['target'] and
                json.loads(s['PacketCalibration']) == job['calibration'] == ref['calibration']
                and json.loads(s['PacketInputs']) == rows, 'frozen model')
    require(final['PacketPhase'] == 'Done' and not final['PacketError'] and
            int(final['PacketWindows']) == len(rows), 'incomplete')
    model = json.loads(job['model'])
    cue = model['prefix']
    require(cue['ticks'] == [490,510] and cue['radius'] > 0, 'cue')
    meta, = use['raw']
    with gzip.open(folder/'raw'/(meta['name']+'.gz'),'rb') as f:
        data = f.read()
    require(len(data) == meta['bytes'] and sha256(data).hexdigest() == meta['sha'], 'raw')
    head, body = data.split(b'\n',1)
    info = json.loads(head)
    size = WINDOW.size + COUNT*ROW.size
    require(info['version'] == 1 and info['frequency'] == 20000 and
            info['samples'] == COUNT and valid_id(info['revision']) and
            info['request'] == model['request'] and len(body) == len(rows)*size, 'trace')
    results = []
    histories = []
    for i,ticks in enumerate(cases):
        pos = i*size
        stage, index, level, *isi = WINDOW.unpack_from(body,pos)
        expected = [(b-a)/20000 for a,b in zip([0]+ticks,ticks)]
        if len(ticks) == 3:
            expected.append(-1.)
        require((stage,index,level,isi) == (3,i,model['threshold'],expected), 'window')
        record = memoryview(body)[pos+WINDOW.size:pos+size]
        time, source, out, v, h = zip(*ROW.iter_unpack(record))
        active = {k for a in ticks for k in range(a,a+20)}
        require(all(abs(time[j]-time[0]-j/20000) < 2e-12 and
                    source[j] == float(j in active) and out[j] in (0.,1.) and
                    h[j] == level and math.isfinite(v[j]) for j in range(COUNT)), 'sample')
        spikes = [k for k,u in enumerate(out) if u and (k==0 or not out[k-1])]
        origin = source.index(1.)
        v1,v2 = v[origin+470],v[origin+490]
        distance = math.hypot(v1-cue['v1'],v2-cue['v2'])
        if window:
            distance=min(math.hypot(v[origin+470+i]-cue['v1'],v[origin+490+i]-cue['v2'])
                         for i in (-1,0,1))
        flag = origin+490+int(window) if distance < cue['radius'] else -1
        absolute = math.hypot(v[490]-cue['v1'],v[510]-cue['v2']) < cue['radius']
        histories.append(v[origin:origin+500])
        results.append(dict(ticks=ticks, onset=origin, flag=flag, fixed=absolute,
                            first=v1, second=v2, distance=distance, spikes=spikes,
                            peak=max(v), peak_tick=v.index(max(v))))
    require([v['spikes'] for v in results] == json.loads(final['PacketResponses'])
            and sum(len(v['spikes']) for v in results) == int(final['PacketSpikes']),
            'spike mismatch')
    require([v['flag'] for v in results] == json.loads(final['PacketPrefixTicks']),
            'live prefix mismatch')
    require([v['spikes'] for v in results] == [[544],[],[],[543],[545],[]]
            and [v['flag'] for v in results] == ([511,511,511,510,512,-1] if window else [510,510,510,509,511,-1])
            and [v['fixed'] for v in results] == [True,True,True,False,False,False],
            'D319 controls')
    require(all(h == histories[0] for h in histories[1:5]),
            'aligned pre-fourth potential changed')
    return dict(model=model['sha256'], binary=use['binary'], trace=meta['sha'],
                threshold=level, radius=cue['radius'], windows=results,
                same_prefix=histories[0] == histories[1] == histories[2],
                worst_aligned_error=max(abs(a-b) for h in histories[1:5]
                                        for a,b in zip(h,histories[0])))


if __name__ == '__main__':
    print(json.dumps(check(*sys.argv[1:]),sort_keys=True,allow_nan=False,indent=2))
