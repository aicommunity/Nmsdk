"""Build the separate C17R diagnostic input source from an existing Linux build.

Does not edit the production source, libraries, executable, or the trained model.
This instrument accepts only the two frozen four-pulse inputs repeated twice.
In rows 2 and 3 emit a preceding pulse 100 ticks before the original train.
"""
from pathlib import Path
import json
import shlex
import shutil
import subprocess
import sys


def instrument(s):
    def edit(old,new):
        nonlocal s
        if s.count(old)!=1:
            raise ValueError('unexpected controller version: '+old)
        s=s.replace(old,new)
    edit('header{{"version",1}', 'header{{"version",2},{"history_ticks",100}')
    edit('matrix.Assign(4,1,0.);', '''Require(pass==3 && baseline==5 && panel.size()==4 &&
                panel[0]==panel[2] && panel[1]==panel[3],"history_inputs");
        const int offset=index>=2;
        if(offset && int(dataset->MaxSpikesPerFeature)!=5)dataset->MaxSpikesPerFeature=5;
        matrix.Assign(4+offset,1,0.);
        if(offset)matrix(0,0)=ticks[0]/20000.;''')
    edit('matrix(i,0)=ticks[i]<0 ? -1. : (ticks[i]-(i?ticks[i-1]:0))/20000.;',
         'matrix(i+offset,0)=(!i && offset ? 100 : ticks[i]-(i?ticks[i-1]:0))/20000.;')
    modern='bool physicalFormat=' in s
    expected='4+int(index>=2)' if modern else '4+offset'
    edit('data.GetRows()==4 && data.GetCols()==1',f'data.GetRows()=={expected} && data.GetCols()==1')
    columns='data.GetRows()' if modern else '4+offset'
    edit('for(int i=0;i<4;++i)*samples << data(i,0);',
         f'for(int i=0;i<5;++i)*samples << (i<{columns} ? data(i,0) : -1.);')
    edit('Require(onsets<4 && pattern[onsets]==tick,"packet_stimulus_tick");',
         '''const int offset=index>=2;
            Require(onsets<4+offset && (offset && !onsets ? pattern[0] :
                    pattern[onsets-offset]+100*offset)==tick,"packet_stimulus_tick");''')
    edit('onsets==(pattern[3]<0 ? 3 : 4)','onsets==4+int(index>=2)')
    if 's.readCalibration(ticks,spec.object())' in s:
        edit('if(start && s.labelled) {','''Require(!start && baseline==5,"history_inference_only");
            if(start && s.labelled) {''')
    else:
        edit('if(start){\n                s.panel={ticks};','''Require(!start && baseline==5,"history_inference_only");
            if(start){
                s.panel={ticks};''')
    return s


def build(base,work,exe,transform=instrument):
    work.mkdir()
    target=base/'build'
    unit,=[x for x in json.loads((target/'compile_commands.json').read_bytes())
           if x['file'].endswith('/PacketController.cpp')]
    src=Path(unit['file'])
    diagnostic=work/src.name
    diagnostic.write_text(transform(src.read_text()))
    obj=work/(src.name+'.o')
    cmd=shlex.split(unit['command'])
    cmd[cmd.index(str(src))]=str(diagnostic)
    cmd[cmd.index('-o')+1]=str(obj)
    subprocess.run(cmd+['-I',str(src.parent)],cwd=unit['directory'],check=True)
    lib=work/'libNmsdk-PulseLib.core.a'
    shutil.copyfile(target/'lib/Release'/lib.name,lib)
    subprocess.run(['ar','rs',lib,obj],check=True)
    cwd=target/'App/NeuroModelerConsole'
    cmd=shlex.split((cwd/'CMakeFiles/NeuroModelerConsole.dir/link.txt').read_text())
    cmd[cmd.index('../../lib/Release/'+lib.name)]=str(lib)
    dest=base/'runtime/Release'/exe
    if dest.exists():
        raise FileExistsError(dest)
    cmd[cmd.index('-o')+1]=str(dest)
    subprocess.run(cmd,cwd=cwd,check=True)


if __name__=='__main__':
    build(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3])
