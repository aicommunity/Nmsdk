"""Collect verified, path-independent evidence from the GUI drivers. Directories are relative to BUILD."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import xml.etree.ElementTree as ET


def load(path):
    return json.loads(path.read_bytes())


def verify_archive(folder):
    expected=None
    for cycle in range(3):
        path=folder/f'roundtrip{cycle}'
        meta=load(path/'experiment.json')
        assert meta['schema']=='pulse.experiment/1' and meta['study']['name']
        if expected is not None:
            assert meta==expected,(folder,cycle,'archive changed')
        expected=meta
        for member,digest in meta['sha256'].items():
            assert hashlib.sha256((path/member).read_bytes()).hexdigest()==digest,(path,member)
        ET.parse(path/'comparison.xml')
        assert (path/'comparison.csv').stat().st_size>30
    return expected


def studies(folders):
    results={}
    for directory in folders:
        for report in sorted(directory.glob('*/result.json')):
            row=load(report)
            assert not row['issues'] and row['code']==0,report
            job=row['job']
            results[job]=row
            folder=report.parent
            if (folder/'roundtrip0').exists():
                meta=verify_archive(folder)
                row['cycles_verified']=3
                if job=='mean':
                    assert len(meta['stages'])==1 and meta['stages']==meta['console']
                    assert len(meta['stages'][0]['bits'])==150
                    row['errors']=meta['stages'][0]['errors']
                if job=='steps':
                    first=load(folder/'beforeRestore/experiment.json')
                    assert len(first['history'])==5 and len(first['study']['partial'])==1 and not first['complete']
                    assert len(meta['history'])==1 and not meta['study']['partial'] and not meta['complete']
                if job=='changed':
                    assert meta['conditions']['threshold']!=meta['study']['baseline']['threshold']
                    with (folder/'roundtrip0/comparison.csv').open(encoding='utf-8-sig',newline='') as stream:
                        assert all(not fields[-1] for fields in list(csv.reader(stream))[1:])
                if job=='network':
                    observed=[sample for sample in meta['responses'] if sample['stage']=='panel']
                    panel=meta['study']['panel']
                    assert len(observed)==len(panel)==30
                    counts=dict(correct=0,wrong=0,silent=0,multiple=0)
                    for raw,entry in zip(observed,panel):
                        sample=raw['pattern']['dataset'][0]
                        assert sample['id']==entry['id'] and sample['pattern']==entry['pattern']
                        native=[i for i,channel in enumerate(raw['outputs']) if channel['rises']]
                        assert native==entry['native'],entry
                        key=('silent' if not native else 'multiple' if len(native)>1 else
                             'correct' if meta['labels'][native[0]]==sample['class'] else 'wrong')
                        counts[key]+=1
                    row['decisions']=counts
    assert results['all']['opened']==272
    return results


def collect(args):
    build=args.build
    rows=studies([build/name for name in args.studies])
    for key in ['mean','network','train','check','steps','changed','pca','Legacy-SpikeTrainer','Legacy-XOR']:
        assert rows[key]['cycles_verified']==3,key
    assert all(f'v{i}' in rows for i in range(8)) and 'paper' in rows and 'stopConsole' in rows
    result=dict(structural=rows)
    for name in ('panel','scenarios'):
        cases=load(build/getattr(args,name)/'results.json')
        assert len(cases)==(32 if name=='panel' else 18),name
        for item in cases:
            assert item.pop('events')[-1]=='PASS' and item['passed'] and item['rc']==0,item
        result[name]=cases
    lab={}
    for mode,count in [('catalog',8),('opening',9),('switch',8)]:
        path=build/(args.lab+mode)
        for i in range(count):
            lines=(path/str(i)/'tests.log').read_text(encoding='utf8').splitlines()
            assert lines[-1]=='DONE' and not any(s.startswith('FAIL') for s in lines),(path,i)
        lab[mode]=count
    opened=(build/(args.lab+'all')/'0/tests.log').read_text(encoding='utf8').splitlines()
    assert opened[-1]=='DONE'
    names={line[9:] for line in opened if line.startswith('OK start ')}
    assert len(names)==68,len(names)
    lab['opened']=len(names)
    result['neuronLab']=lab
    args.out.mkdir(exist_ok=True,parents=True)
    (args.out/'gui.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('build',type=Path)
    parser.add_argument('--studies',nargs='+',required=True)
    parser.add_argument('--scenarios',required=True)
    parser.add_argument('--panel',required=True)
    parser.add_argument('--lab',required=True,help='prefix of catalog, opening, switch directories')
    parser.add_argument('--out',type=Path,required=True)
    collect(parser.parse_args())
