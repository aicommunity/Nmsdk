"""One physical S25-N control for the configuration missing from the A-S projects."""
from pathlib import Path
import json
import shutil
import sys
import time
from .compare_c16 import windows
from .compare_c17 import check_prediction
from .compare_c18 import axon
from .compare_direct import BINARY
from .compare_packet_families import native
from .packet_family_study import require, read, write, sealed, sha, setup

METHOD='A-coupled'


def proposal(folder):
    old=folder.parent.parent
    pred=read(old/'C25R/open.json')['S25/S25-N']['coupled']
    require(pred['settings'].split()[1:5]==['561','200','108','40'],'unexpected proposal')
    return {METHOD:pred}


def declaration(folder):
    c,d,h=sealed(folder.parent.parent/'S25/S25-N')
    return dict(binary=BINARY,known_target=True,design=c['design'],sealed=c['sealed'],
                text=sha(folder.parent/'protocol321.txt'),source=sha(Path(__file__)),
                original=sha(folder.parent.parent/'S25/manifest.json'))


def start(folder):
    folder.mkdir()
    shutil.copytree(folder.parent.parent/'S25/S25-N/sealed',folder/'sealed')
    write(folder/'prediction.json',proposal(folder))
    write(folder/'declaration.json',dict(declaration(folder),time=time.time()))
    setup(folder,BINARY,[METHOD])


def verify(folder,tmp):
    origin=folder.parent.parent/'S25/S25-N'
    reg=read(folder/'declaration.json')
    c,d,h=sealed(folder)
    require((c,d,h)==sealed(origin) and reg==dict(declaration(folder),time=reg['time'])
            and read(folder/'experiment.json')['start']>=reg['time'],'changed study')
    pred=proposal(folder)
    require(read(folder/'prediction.json')==pred and read(folder/'experiment.json')['binary']==BINARY,'forecast')
    r,rows=native(folder,METHOD)
    check_prediction(pred[METHOD],r)
    require([z['ticks'] for z in rows]==[x.ticks for x in d.test],'panel order')
    axon(folder,tmp,METHOD,r,rows,d)
    original=json.loads(read(origin/'A-full/training.json')['model'])['request']
    q=r['request']
    require(original['delays']==q['unit_links'] and all(original[k]==q[k] for k in ('gain','turn_on','center')),
            'different chain')
    differences={}
    for phase,n in zip(['train','part0','part1','part2','cold'],[51,11,11,11,1]):
        left=windows(origin/'A-full'/('A-full-'+phase))
        right=windows(folder/METHOD/(METHOD+'-'+phase))
        unequal=[a!=b for a,b in zip(left,right,strict=True)]
        require(len(unequal)==n,'record count')
        differences[phase]=sum(unequal)
    return dict(known_target=True,design=c['design'],sealed=c['sealed'],target=d.target.ticks,
                results={METHOD:r},different_windows_vs_full=differences)


if __name__=='__main__':
    print(json.dumps(verify(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
