"""Controlled substitutions on private SingleComparison copies, one input pulse."""
from midpoint import configure,store_pair,read,setp,root,exe,table,Path,np,sys,xml
from buffered import capture
import shutil,hashlib
src=Path(sys.argv[1])/'SingleZero/0'
base=Path(sys.argv[2])
folder='Results/GUI-Replay/Activation/Recharge'
out=root/folder
out.mkdir(parents=True,exist_ok=True)
b=dict(cases=[dict(id='Single',Ns=1,Nd=0,Mode=0,stimulus=dict(start=.1))])
rows=[]
repeats=[]
for hz in [8000,16000,32000,64000]:
    for stage in [-1,0,1,2,3,4]:
        label=f'{hz}-S{stage}'
        for trial in [1,2]:
            d=base/label/str(trial)
            d.mkdir(parents=True)
            shutil.copyfile(src/'Interface.xml',d/'Interface.xml')
            ini=(src/'project.ini').read_bytes()
            assert ini.count(b'TimeStep>8000<')==2
            (d/'project.ini').write_bytes(ini.replace(b'TimeStep>8000<',f'TimeStep>{hz}<'.encode()))
            t=read(src/'Model_00.xml')
            c=t.find('Model/Components')
            setp(c.find('Single'),LocateEvents=stage>=0)
            links=t.find('Model/Links')
            row=xml.SubElement(links,'elem',Type='ULink')
            xml.SubElement(row,'Item',Type='ULinkSide',Name='SwitchOffset',Index='-1').text='Single'
            xml.SubElement(row,'Connector',Type='ULinkSide',Name='InputMatrixData',Index='-1').text='Recorder'
            configure(t,b,hz,max(0,stage),align_delay=hz!=8000)
            store_pair(t,d)
            raw=capture(exe,d,hz//5,in_memory=True)
            pulse=raw['PGenerator.Output'][:,0]
            assert np.array_equal(np.flatnonzero(pulse),np.arange(hz//10,hz//10+hz//1000)),np.flatnonzero(pulse)
            if hz==8000 and stage==0:
                with np.load(out.parent/'SingleZero.npz') as prev:
                    for k,v in prev.items():assert np.array_equal(raw[k],v[:len(pulse)]),k
            h=hashlib.sha256()
            for k,v in sorted(raw.items()):h.update(v.tobytes())
            repeats.append([hz,stage,trial,h.hexdigest()])
            if trial==2:
                assert repeats[-1][-1]==repeats[-2][-1]
                continue
            np.savez_compressed(out/(label+'.npz'),**raw)
            for model,key,voltage in [('native','NSingle.LTZone','NSingle.LTZone.OutputPotential'),('reference','Single','Single.Output')]:
                v=raw[voltage][:,0]
                level=raw[key+('.Output' if model=='native' else '.Signal')][:,0]
                changes=np.diff(level,prepend=0)
                offset=raw.get(key+'.SwitchOffset')
                if offset is None:
                    offset=np.column_stack([np.where(changes==sign,1/hz,-1) for sign in [1,-1]])
                else:
                    assert np.array_equal(changes,(offset[:,0]>=0)*1-(offset[:,1]>=0)*1)
                def stamps(a):
                    idx=np.flatnonzero(a>=0)
                    return ((idx/hz+a[idx])-.1)*1000
                on,off=map(stamps,offset.T)
                on=on[on>=0];off=off[off>=0]
                assert len(on)==len(off)>0 and np.all(off>on)
                for j,(a,z) in enumerate(zip(on,off)):
                    start=round(.1*hz)+int(np.floor(a*hz/1000))
                    end=round(.1*hz)+int(np.floor(on[j+1]*hz/1000)) if j+1<len(on) else len(v)
                    rows.append([hz,stage,model,len(on),j+1,a,z,z-a,min(v[start:end])])
        print(label,[(r[2],r[3],round(r[8],5)) for r in rows if r[:2]==[hz,stage] and r[4]==1],flush=True)
table(folder+'/Pulses','Hz stage implementation count index onset_ms offset_ms duration_ms minimum_au',rows)
table(folder+'/Repeat','Hz stage trial sha256',repeats)
