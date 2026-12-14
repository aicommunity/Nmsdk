"""Replay the exact LIF sample pinned by the 2025 integration tests with the current release."""
from parallel_parents import read,write,lab,git,sp,hashlib
from native import execute,read as xml
from pathlib import Path
import sys,re,os

repo=lab/'Nmsdk-Bin.git'
original='Configs/Samples/LIF-Neuron'
restored='Configs/SpikeSamples/NM-Neurons/LIF-Neuron'
def blob(store,rev,path):
    oid=git(store,'rev-parse',rev+':'+path).strip()
    data=sp.check_output(['git','--no-optional-locks','--no-lazy-fetch','-C',str(store),'cat-file','blob',oid])
    assert hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==oid
    return oid,data

def main(work):
    refs=[r for r in read('Secondary-References') if r['name'].startswith('TestLIFNeuron')]
    assert len(refs)==4 and len({r['revision'] for r in refs})==1
    rev=refs[0]['revision']
    tests=[]
    for r in refs:
        sha,src=blob(lab/'Nmsdk.git',rev,r['source'])
        assert sha==r['blob'] and ('/Bin/'+original).encode() in src
        assert not re.search(rb'\b(TauM|Cm)\b',src)
        for match in re.finditer(rb'TEST_F\((\w+),\s*(\w+)\)',src):
            tests.append([rev,r['source'],sha,src[:match.start()].count(b'\n')+1,match[1].decode(),match[2].decode()])
    assert len(tests)==16
    pin=git(lab/'Nmsdk.git','rev-parse',rev+':Bin').strip()
    assert pin=='413eb7d523a926b3a477b8d3fa3e9b0e9009e50d'
    work.mkdir(parents=True)
    records=[];snapshots={};cycles=[]
    keys=[r for r in read('Configuration-Decisions') if r['project'].startswith(restored+'/')]
    assert len(keys)==46
    exe=Path(os.environ['NM_CONSOLE']).resolve()
    binary=hashlib.sha256(exe.read_bytes()).hexdigest()
    for stage,store,ref,path in [('pinned',repo,pin,original),('pre',repo,'bfb7f2ca1^',original),
                                 ('post',repo,'bfb7f2ca1',original),('restored',Path('Bin'),'HEAD',restored)]:
        commit=git(store,'rev-parse',ref).strip()
        d=work/stage
        d.mkdir()
        for name in ['Model_00.xml','Parameters_00.xml','Interface.xml','project.ini']:
            oid,raw=blob(store,commit,path+'/'+name)
            records.append([stage,commit,path+'/'+name,oid])
            if name=='project.ini':
                assert not re.search(rb'([A-Za-z]:[\\/]|[.][.][\\/])',raw)
                raw=raw.replace(b'<DebugModeFlag>1',b'<DebugModeFlag>0')
            (d/name).write_bytes(raw)
        def values():
            trees={name:xml(d/name).getroottree() for name in ['Model_00.xml','Parameters_00.xml']}
            result=[]
            for r in keys:
                node,=trees[Path(r['project']).name].xpath(r['xpath'])
                result.append(float(node.text.replace(',','.')))
            return result
        snapshots[stage]=values()
        if stage not in ('pinned','restored'):continue
        for trial in range(1,4):
            log=d/f'cycle-{trial}.log'
            files=[d/name for name in ('Model_00.xml','Parameters_00.xml')]
            marker=946684800
            for f in files:os.utime(f,(marker,marker))
            interface=(d/'Interface.xml').read_bytes()
            execute(exe,d,['-s','-t','0.001','-S','-x'],log)
            assert all(f.stat().st_mtime>marker for f in files)
            assert interface==(d/'Interface.xml').read_bytes()
            current=values()
            assert current==snapshots[stage],[(keys[i]['xpath'],v) for i,v in enumerate(current) if v!=snapshots[stage][i]]
            snapshots[stage+str(trial)]=current
            cycles.append([stage,trial,binary,len(current),*[hashlib.sha256(f.read_bytes()).hexdigest() for f in files]])
    assert snapshots['pinned']==snapshots['pre']==snapshots['restored']
    assert all(x!=y for x,y in zip(snapshots['pre'],snapshots['post']))
    for k in ('Model_00.xml','Parameters_00.xml'):
        assert len({r[3] for r in records if r[0] in ('pinned','pre') and r[2].endswith(k)})==1
    write('Secondary-LIF-Tests','revision path blob line fixture test',tests)
    write('Secondary-LIF-Files','stage commit path blob',records)
    write('Secondary-LIF-Cycles','stage cycle console_sha256 unchanged model_sha256 parameters_sha256',cycles)
    write('Secondary-LIF-Values','file xpath '+' '.join(snapshots),
          [[Path(r['project']).name,r['xpath'],*[v[i] for v in snapshots.values()]] for i,r in enumerate(keys)])
    print(len(tests),len(keys),len(cycles),binary)

if __name__=='__main__':main(Path(sys.argv[1]).resolve())
