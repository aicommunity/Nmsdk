"""A295. Repeat on the unchanged C25 inputs with physical unit paths."""
from pathlib import Path
import json
import sys
import subprocess
from .compare_c16 import windows
from .compare_c17 import check_prediction
from .compare_c18 import axon
from .compare_packet_families import native
from .compare_c21 import output
from .packet_family_study import require, read, write, sealed, sha, setup

BINARY='1557a4583307865c6b81ceca34f31a1c0cdf387393c43cf021540cbde69f206f'
SOURCE='94c5b844449329a5b686a8de0a2e0b6f9847c14dca11a97db9f5a3f6b88dc5ad'
METHOD='A-coupled'


def forecast(parent,tmp):
    # All comparisons are limited to the initial training/calibration files.
    history={}
    for task in ['S25/S25-N',*['C'+str(i) for i in range(16,26)]]:
        job=read(parent/task/'A-S/A-S-train.json')
        require(job['train'] and not job['model'] and not job['inputs'],'training only')
        text=''.join(' '.join(map(str,row))+'\n' for row in [job['target'],*job['calibration']])
        def solve(mode):
            proc=subprocess.run([tmp/'check_c17r_fit',mode],text=True,input=text,
                                capture_output=True,timeout=60)
            require(proc.returncode in (0,2),'unexpected exit')
            return dict(row.split(' ',1) for row in proc.stdout.splitlines())
        a,b=solve('A-joint'),solve(METHOD)
        require((a!=b)==(task=='C25'),'changed outside C25')
        history[task]=dict(original=a,coupled=b)
    last=history['C25']
    require(last['original']['refused']=='training gap' and 'accepted' in last['coupled'],'coupling')
    return history


def prepare(root,tmp):
    history=forecast(root.parent,tmp)
    write(root/'open.json',history)
    write(root/'prediction.json',{METHOD:history['C25']['coupled']})
    setup(root,BINARY,[METHOD])


def verify(root,tmp):
    c,d,h=sealed(root)
    origin=root.parent/'C25'
    require((c,d,h)==sealed(origin),'panel change')
    reg=read(root/'declaration.json')
    require(reg['sealed']==c['sealed'] and reg['design']==c['design'] and reg['known_target']
            and reg['binary']==BINARY and sha(root/'source.tar')==reg['source']==SOURCE
            and reg['analysis']==sha(origin/'development/diagnosis.txt'),'study')
    history=forecast(root.parent,tmp)
    pred={METHOD:history['C25']['coupled']}
    require(read(root/'prediction.json')==pred and read(root/'open.json')==history
            and read(root/'experiment.json')['binary']==BINARY,'forecast')
    r,rows=native(root,METHOD)
    check_prediction(pred[METHOD],r)
    require([z['ticks'] for z in rows]==[x.ticks for x in d.test],'panel order')
    free=axon(root,tmp,METHOD,r,rows,d)
    output(tmp,{METHOD:'C25R'},{METHOD:r},{METHOD:rows},{METHOD:free},rows)
    differences={}
    original=read(origin/'A-full/training.json')
    if not original['error']:
        for phase,n in zip(['train','part0','part1','part2','cold'],[51,11,11,11,1]):
            left=windows(origin/'A-full'/('A-full-'+phase))
            right=windows(root/METHOD/(METHOD+'-'+phase))
            unequal=[a!=b for a,b in zip(left,right,strict=True)]
            require(len(unequal)==n,'record count')
            differences[phase]=sum(unequal)
    return dict(known_target=True,design=c['design'],sealed=c['sealed'],target=d.target.ticks,
                results={METHOD:r},different_windows_vs_full=differences)


if __name__=='__main__':
    print(json.dumps(verify(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
