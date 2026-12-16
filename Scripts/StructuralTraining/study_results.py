"""Audit emitted reports against archived measurements without updating their values."""
import argparse
import csv
import struct
import json
from pathlib import Path
import xml.etree.ElementTree as ET
from catalog_inventory import bin_dir,root

parser=argparse.ArgumentParser()
parser.add_argument('build',type=Path)
parser.add_argument('--matrix',default='ec-fast')
parser.add_argument('--pca',default='ec-pca')
parser.add_argument('--panel',default='panel6')
parser.add_argument('--extra',help='layout, subset and classifier panel runs')
parser.add_argument('--out',type=Path)
args=parser.parse_args()
build=args.build.resolve()
out=args.out or build/'catalog-results'
out.mkdir(parents=True,exist_ok=True)
reports=root/'Reports/StructuralTraining'


def write_table(name,rows):
    with (out/name).open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(rows)


def lines(f):
    return {r['event']: r for r in map(json.loads,f.read_bytes().splitlines())}


def demos():
    results=[]
    for f in sorted((build/args.matrix).glob('*.jsonl')):
        old=reports/'trials'/f.name
        if not old.exists():
            old=reports/'trials'/f.name.replace('restore','matrix')
        now,prior=lines(f),lines(old)
        assert 'passed' in now and 'passed' in prior
        fields=0
        for key in ('initial','trained','first','continued','prior','next'):
            if key not in now:
                continue
            assert key in prior,key
            for field in set(prior[key]) & set(now[key]) - {'wall_ms','event'}:
                assert prior[key][field]==now[key][field],(f,key,field)
                fields+=1
        assert fields>10
        r=now['trained']
        results.append(dict(case=f.stem,reference=old.name,fields_checked=fields,
                            seconds=r['seconds'],steps=r['steps'],effective=r['effective'],
                            D=r['D'],S=r['S'],first=now['first']['native'],
                            reload='reload' in now))
    assert len(results)==20
    write_table('training.csv',results)
    observed=build/args.pca/'structural/PCAReplay/observed.json'
    ref=bin_dir/'Configs/StructuralTraining/PCAReplay/autoPreset.json'
    a,b=json.loads(observed.read_bytes()),json.loads(ref.read_bytes())
    for key in ('samples','bits','rising_steps'):
        assert a[key]==b[key],key
    (out/'pca.json').write_text(json.dumps({k:a[k] for k in ('samples','bits','rising_steps')},indent=1)+'\n',encoding='utf8')
    print(len(results),'training fixtures and protocols, PCA',len(a['bits']),len(a['rising_steps']))


def neutral(folder,meta):
    """QDataStream, BigEndian, serialized sample v2. No interpolation."""
    assert meta['traceVersion']==2 and meta['fullTraces']
    data=(folder/'traces.bin').read_bytes()
    pos=0
    def get(fmt):
        nonlocal pos
        pack=struct.Struct('>'+fmt)
        values=pack.unpack_from(data,pos)
        pos+=pack.size
        return values
    for series in meta['history']+meta['responses']:
        count,=get('I')
        found=series.get('stage')=='neutral'
        onset=[None]*5
        peak=[None]*5
        high=[float('-inf')]*5
        for n in range(count):
            t,total,output=get('ddd')
            for j in range(7):
                k,=get('I')
                if not found or j not in (0,2):
                    pos+=k*8
                    continue
                assert k==5
                for i,x in enumerate(get('5d')):
                    if j==0 and x>1e-5 and onset[i] is None:onset[i]=t
                    if j==2 and x>high[i]:high[i]=x;peak[i]=t
        if found:
            assert count==1333 and None not in onset and None not in peak
            return onset,peak
    raise ValueError(folder)


def inputs():
    saved=json.loads((root/'Reports/StructTrainAutoPreset/SynapseComparison/results.json').read_bytes())
    signals={'Equal-'+str(row['key'])+'-'+row['mode']:row['neutral'] for row in saved
             if row['scheme']=='Equal' and row['rep']==1}
    timings=[]
    catalog=json.loads((bin_dir/'Configs/StructuralTraining/Catalog/catalog.json').read_bytes())
    fields=catalog['metrics']
    results=[]
    for card in catalog['projects']:
        key=card['name']
        if not key.startswith('Equal-'):continue
        run=build/args.panel/key
        assert not json.loads((run/'result.json').read_bytes())['issues'],key
        folder=run/'panel'
        ET.parse(folder/'comparison.xml')
        meta=json.loads((folder/'experiment.json').read_bytes())
        assert meta['study']['name']==key and meta['complete']
        assert meta['conditions']==meta['study']['baseline'],key
        with (folder/'comparison.csv').open(encoding='utf-8-sig',newline='') as stream:
            rows={v[0]:v[1:] for v in list(csv.reader(stream))[1:]}
        ref={r['key']:r['value'] for r in card['references'][0]['values']}
        assert meta['final']['lengths']==ref['D'] and meta['final']['synapses']==ref['S']
        assert len(meta['history'])==ref['steps'] and abs(meta['seconds']-ref['seconds'])<1e-8
        if 'effective' in ref:
            assert ref['effective']==meta['effective'],key
            assert ref['tail']==ref['steps']-ref['effective']
        peak,amp=(rows[fields[k]] for k in ('max_ms','error_pct'))
        assert peak[4] and amp[4]
        assert abs(float(peak[4]))<=0.500001 and abs(float(amp[4]))<1e-5,key
        onset,times=neutral(folder,meta)
        for i in range(5):
            ref_t=signals[key]['t'][i]
            ref_input=signals[key]['inputs'][i]
            timings.append(dict(case=key,branch=i+1,input_ms=1000*onset[i],control_input_ms=1000*ref_input,
                          peak_ms=1000*times[i],control_peak_ms=1000*ref_t,
                          transit_diff_ms=round((times[i]-onset[i]-ref_t+ref_input)*1000,8)))
        results.append(dict(case=key,seconds=meta['seconds'],steps=len(meta['history']),effective=meta['effective'],
                            other_steps=len(meta['history'])-meta['effective'],D=ref['D'],S=ref['S'],
                            peak_ms=peak[3],reference_ms=peak[2],diff_ms=peak[4],
                            error_pct=amp[3],reference_pct=amp[2],diff_pp=amp[4]))
    assert len(results)==39 and len(timings)==195
    assert all(r['transit_diff_ms']==0 for r in timings),'Delay from actual onset changed'
    write_table('panel.csv',results)
    write_table('timings.csv',timings)
    print(len(results),'runs. Nonzero peak deltas',[(r['case'],r['diff_ms']) for r in results if abs(float(r['diff_ms']))>1e-7])


def networks():
    def events(path,subset):
        result=[]
        for item in map(json.loads,path.read_bytes().splitlines()):
            item.pop('wall_ms',None)
            if subset and item.get('event') not in ('initial','trained','first','reload','replaced','class','passed'):
                continue
            result.append(item)
        assert result[-1]['event']=='passed',path
        return result

    summary=[]
    changed=[]
    for case in ('MC01Learner-layout','MC01Trainer-layout','MC03Learner-subset','MC03Trainer-subset',
                 'MC01Trainer-matrix','SpikeLearner-matrix','SpikeTrainer-matrix'):
        source=reports/'trials'/(case.replace('-subset','-matrix')+'.jsonl')
        run=events(build/args.extra/(case+'.jsonl'),'-subset' in case)
        old=events(source,'-subset' in case)
        if case=='MC01Trainer-matrix':
            # The archived driver only recorded the first training example.
            extra=[dict(x) for x in run if x['event'].startswith('alternate')]
            assert [x.pop('event') for x in extra]==['alternate','alternate-reload']
            assert extra[0]==extra[1]
            run=[x for x in run if not x['event'].startswith('alternate')]
        assert len(run)==len(old),(case,len(run),len(old))
        count=len(changed)
        for index,(record,prior) in enumerate(zip(run,old)):
            # Some older MC traces predate explicit link counters. Verify
            # those against the known three-class graph, never against zero.
            extra=set(record)-set(prior)
            if extra:
                assert prior.get('event')=='initial' and extra=={'links','inhibitory'},(case,index,extra)
                assert case.startswith('MC') and record['links']==prior['prototypes'] and record['inhibitory']==6
            # Compare native outputs and peaks verbatim. PulseLib 15a9f01
            # changed the optional zero-peak tie rule before this branch.
            if record.get('potential')!=prior.get('potential'):
                assert case=='MC01Trainer-matrix' and record['event']=='panel'
                assert record['peaks']==[0,0,0] and record['native']==[]
                assert prior['potential']==[0,1,2] and record['potential']==[]
                changed.append(dict(case=case,iris=record['id'],peaks=record['peaks'],native=record['native'],
                                    control=prior['potential'],current=record['potential'],change='15a9f01'))
                prior={k:v for k,v in prior.items() if k!='potential'}
            assert all(record.get(k)==value and k in record for k,value in prior.items()),(
                case,index,record.get('event'),[k for k in prior if record.get(k)!=prior.get(k)])
        summary.append(dict(case=case,reference=source.name,compared=len(run),potential_changes=len(changed)-count,
                            panel=sum(v.get('event')=='panel' for v in run)))
    assert len(changed)==15
    write_table('potential.csv',changed)
    write_table('networks.csv',summary)


if __name__=='__main__':
    demos()
    inputs()
    if args.extra: networks()
