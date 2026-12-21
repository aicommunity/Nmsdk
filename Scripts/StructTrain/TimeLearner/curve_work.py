"""D445/A372. Insert counters only in copies, never in the projects or production build."""
import json
from pathlib import Path
import subprocess
import sys
import shlex


def instrument(src,folder):
    folder.mkdir()
    def insert(text,anchor,call):
        assert text.count(anchor)==1,anchor
        return text.replace(anchor,anchor+'\n    account('+call+');')
    for f in src.glob('*.h'):
        t=f.read_text()
        if f.name=='PacketFit.h':
            # The two unaltered component entry points are inline forwarding functions.
            # Check this in the supplied wrapper headers before removing the RDK dependency.
            for k,fun in [('NNeuronAxoneTimeLearner','trainAxon'),('NNeuronTimeLearnerBranch','trainBranch')]:
                wrapper=(src.parent/'entry'/(k+'.h')).read_text()
                body=wrapper.split('TrainShortPacket(',1)[1].split('{',1)[1].split('}',1)[0].strip()
                assert body=='return TimeLearner::ShortPacket::'+fun+'(target,'+('history,' if fun=='trainBranch' else '')+'recover);'
                t=t.replace('#include "'+k+'.h"','').replace('NMSDK::'+k+'::TrainShortPacket(',fun+'(')
        if f.name=='AutonomousShortPacket.h':
            t=insert(t,'inline Spikes stem(const Packet& t, const Axon& a, double edge=.024) {','"stem",Samples')
            t=insert(t,'inline Curve soma(const Packet& starts,const Packet& delays) {','"soma",Samples')
            t=insert(t,'const int end=solo ? b.site : (b.extension ? b.extension : b.length);',
                     'solo?"single":"branch",signal.size(),end+1')
            t=insert(t,'inline Curve transmitter(Packet t,int size) {','"transmitter",size')
        if f.name=='PacketBaselines.h':
            t=insert(t,'inline Curve chain(const Model& m,Packet t,int samples) {','"chain",samples')
        if f.name=='PacketSelective.h':
            t=insert(t,'inline Curve bankResponse(const Branch& b,const Banks& banks,Packet input) {','"banks",Samples,b.extension+1')
        if f.name=='PacketTransfer.h':
            t=insert(t,'inline Trace signal(const Layout& b,Packet t,bool both=false) {',
                     'both?"transfer_two":"transfer_one",Samples,b.end()+1')
            t=insert(t,'inline DisplacedSignal displacedSignal(Packet t,const Displacement& b,bool derivative=false) {',
                     'derivative?"tangent":"displaced",Samples,b.end()+1+int(derivative)')
            if 'struct CloseGroups' in t:
                t=insert(t,'Curve signal(Packet t) const {','"close",Samples,end()+1')
        (folder/f.name).write_text(t)


def run(root,tmp):
    result={}
    flags=shlex.split(subprocess.check_output(['pkg-config','--cflags','--libs','Qt6Core'],text=True))
    for k,jobs in json.loads((root/'inputs.json').read_bytes()).items():
        folder=tmp/k
        instrument(root/k,folder)
        cmd=folder/'counts'
        subprocess.run(['g++','-std=c++17','-O3','-fPIC','-I',str(folder),str(root/'count_curves.cpp'),
                        '-o',str(cmd),*flags],timeout=300,check=True)
        text=''.join(' '.join(map(str,[m,row['baseline'],*row['target']]))+'\n' for m,row in jobs.items())
        data=subprocess.check_output([cmd],input=text,text=True,timeout=600)
        result[k]={}
        for m,line in zip(jobs,data.splitlines(),strict=True):
            obj=json.loads(line)
            assert obj['method']==m and obj['counts'],(m,obj)
            result[k][m]=obj
    return result


if __name__=='__main__':
    print(json.dumps(run(*map(Path,sys.argv[1:])),allow_nan=False,indent=2,sort_keys=True))
