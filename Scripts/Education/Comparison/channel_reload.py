"""Repeat native XML save and reload for both opt-in routing settings."""
from channel_timing import base,Path,sys,read,sha,os,execute
from parallel_parents import write
import shutil

def cycles(program,production,dest):
    rows=[]
    for case,mode in [('constant',1),('mixed',2),('legacy',0)]:
        src=(base/'runs'/'Final'/'1'/case).resolve()
        expected=(src/'timing.tsv').read_bytes()
        for i in range(1,4):
            d=(dest/case/str(i)).resolve()
            d.mkdir(parents=True)
            for name in ['Model_00.xml','Parameters_00.xml','project.ini','Interface.xml']:
                shutil.copyfile(src/name,d/name)
            execute(production,d,['-s','-t','0.01','-S','-x'],d/'save.log')
            params=[]
            for name in ['Model_00.xml','Parameters_00.xml']:
                comp=read(d/name).find('Model/Components')
                for k in ('Sequential','Midpoint'):
                    v=comp.findtext(k+'/Components/Dendrite1_1/Components/ExcChannel/Parameters/SynapticInputMode')
                    params.append(v)
            env=dict(os.environ,NMSDK_EDUCATION_PROBE=str(d/'timing.tsv'),
                     NMSDK_EDUCATION_HZ='2000',NMSDK_EDUCATION_SYNCHANNEL=case)
            execute(program,d,[],d/'console.log',env)
            for log in ('save.log','console.log'):
                assert not any(line.startswith(b'E') for line in (d/log).read_bytes().splitlines())
            data=(d/'timing.tsv').read_bytes()
            print(case,i,params,data==expected,flush=True)
            rows.append([case,i,*params,sha(data),data==expected,sha(production.read_bytes())])
            src=d
    assert all(row[2:6]==[str(m)]*4 and row[-2] for row,m in zip(rows,[1]*3+[2]*3+[0]*3))
    write('Channels-Reload','case save model_P model_C params_P params_C tsv_sha256 identical prod_sha256',rows)
if __name__=='__main__':cycles(*(Path(s).resolve() for s in sys.argv[1:]))
