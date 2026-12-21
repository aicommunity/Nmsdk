"""Replay both file protocols in clean copies. Compare every response and graph to the interactive session.

python -B Scripts/StructuralTraining/compare_protocols.py BUILD --run
python -B Scripts/StructuralTraining/compare_protocols.py BUILD --console BUILD/... --interactive BUILD/...
"""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from catalog_inventory import bin_dir, root

parser = argparse.ArgumentParser()
parser.add_argument('build', type=Path)
parser.add_argument('--run', action='store_true')
parser.add_argument('--console', type=Path)
parser.add_argument('--interactive', type=Path)
parser.add_argument('--mean', type=Path)
parser.add_argument('--out', type=Path)
parser.add_argument('--partial', action='store_true', help='inspect completed stages during a run')
args=parser.parse_args()
build=args.build.resolve()
assets=bin_dir/'Configs'
catalogue=json.loads((assets/'StructuralTraining/Catalog/catalog.json').read_bytes())
cases=[card for card in catalogue['projects'] if card['action']=='epochs' and not card.get('reconstruction')]
console=(args.console or build/'catalog-console').resolve()
interactive=(args.interactive or build/'catalog-interactive').resolve()
out=(args.out or build/'catalog-results').resolve()
out.mkdir(parents=True,exist_ok=True)
runtime=build/'runtime/Release'
suffix='.exe' if sys.platform=='win32' else ''
qt=Path(os.environ.get('QT_ROOT','C:/Qt/5.15.2/msvc2019_64'))
platform=bin_dir/'Platform/Win' if suffix else runtime
path=os.pathsep.join(map(str,[runtime,platform,qt/'bin',os.environ['PATH']]))


def replay(card, native):
    base=interactive if native else console
    dest=base/card['name']
    dest.mkdir(parents=True)
    ini=assets/card['path']
    for name,digest in card['files'].items():
        src=ini.parent/name
        assert hashlib.sha256(src.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==digest
        shutil.copyfile(src,dest/name)
    env=dict(os.environ,PATH=path)
    if native:
        exe=runtime/('StructuralSessionProbeHistory'+suffix)
        env.update(NMSDK_STRUCTURAL_PROBE=str(dest/'native.jsonl'),NMSDK_NATIVE_PROTOCOL=str(card['protocol']),
                   NMSDK_SUBJECT=card['subject'])
        extra=[]
    else:
        exe=platform/('NeuroModelerConsole'+suffix)
        extra=['--start-calc','--calc-time',str(card['limit']),'--exit-after-calc']
    with (dest/'process.log').open('wb') as log:
        print(exe,dest,flush=True)
        subprocess.run([exe,'--config',dest/ini.name,*extra],cwd=dest,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)


def check(card):
    key=card['name']
    if args.run:
        for branch in [False,True]:
            replay(card,branch)
    folder=console/key
    if key=='iris-mean' and args.mean:
        folder=args.mean
    files=list(interactive.glob(key+'*/native.jsonl'))
    assert len(files)==1,files
    log=[json.loads(line) for line in files[0].read_bytes().splitlines() if line.strip()]
    refs={ref['kind']:{v['key']:v['value'] for v in ref['values']} for ref in card['references']}
    def expected(kind,i):
        values=refs[kind]
        return values['series'][i-1] if 'series' in values else values['errors']
    count=card['stages']
    if not args.partial:
        assert log[-1]==dict(event='passed',answers=count*150,iterations=70 if count==14 else 0)
    for stage in range(1,count+1):
        output=folder/f'output_data{stage}.txt'
        answers=[r for r in log if r['event']=='answer' and r['epoch']==stage]
        training=[r for r in log if r['event']=='train' and r['epoch']==stage]
        if args.partial and (not output.exists() or len(answers)<150):
            break
        lines=output.read_text(encoding='utf-8-sig').splitlines()
        graph=[int(x) for x in lines[1].split()]
        bits=[int(x) for x in lines[3:] if x.strip()]
        if args.partial and len(bits)<150:
            break
        assert len(graph)==10 and len(bits)==len(answers)==150 and set(bits)<={0,1}
        assert len(training)==(5 if count==14 else 0),(stage,len(training))
        assert all(r['D']+r['S']==graph for r in answers),(stage,graph,answers[0])
        assert bits==[r['answer'] for r in answers],(key,stage)
        old=card['recorded'][stage-1]
        fp=sum(bits[:50]+bits[100:])
        fn=50-sum(bits[50:100])
        changed=sum(a!=int(z) for a,z in zip(bits,old['bits']))
        summary=dict(case=key,stage=stage,paper=expected('paper',stage),archive=expected('control',stage),
                     console=fp+fn,interactive=fp+fn,fp=fp,fn=fn,iris51=bits[50],iris61=bits[60],
                     changed_from_archive=changed,answers_matched=150,graphs_matched=150,
                     archive_D=' '.join(map(str,old['D'])),archive_S=' '.join(map(str,old['S'])),
                     D=' '.join(map(str,graph[:5])),S=' '.join(map(str,graph[5:])),
                     end_seconds=answers[-1]['time'])
        records.append(summary)
        print(key,stage,summary['archive'],fp+fn,summary['iris51'],summary['iris61'])
        signals.append(dict(case=key,stage=stage,training=training,answers=''.join(map(str,bits)),
                            archive=old['bits'],
                            changed=[i for i,(a,z) in enumerate(zip(bits,old['bits']),1) if a!=int(z)],
                            sha256=hashlib.sha256(output.read_bytes()).hexdigest()))
    if not args.partial:
        assert sum(r['case']==key for r in records)==count


records=[]
signals=[]
for card in cases:
    check(card)
if records:
    with (out/'epochs.csv').open('w',encoding='utf-8-sig',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=records[0],lineterminator='\n')
        writer.writeheader()
        writer.writerows(records)
    (out/'answers.json').write_text(json.dumps(signals,ensure_ascii=False,indent=1)+'\n',encoding='utf8')
