"""Reproduce the measured Article traces by changing only parameters in saved GUI projects."""
from campaign import samples,root,exe,read,save,setp,table,Path,np,hashlib,sys,json
from buffered import capture
from table2022 import batches,settings,digest,dest
from table2022_results import rows
import shutil

target='Results/Table2022/Projects'
out=root/target
files=['project.ini','Model_00.xml','Parameters_00.xml','Interface.xml','README.md']
rates=(8000,64000)

def inputs(b,profile):
    assert profile in ('C2','C3')
    items=[x for x in settings(b) if x['id'].startswith(profile+'_')]
    assert len(items)==len(b['cases'])
    return {x['id'].split('_',1)[1]:x for x in items}

def configure(d,b,profile,hz):
    assert hz in rates
    src=samples/'Article2022'/b['group']
    d.mkdir(parents=True,exist_ok=False)
    for name in files:shutil.copyfile(src/name,d/name)
    ini=d/'project.ini'
    data=ini.read_bytes()
    if hz!=8000:
        for field in [b'DefaultTimeStep',b'GlobalTimeStep']:
            key=b'<'+field+b'>8000<'
            assert data.count(key)==1
            data=data.replace(key,b'<'+field+b'>'+str(hz).encode()+b'<')
        tag=b'<MaxCalculationModelTime>'
        assert data.count(tag)==1 and b'FractionalModelTime' not in data
        data=data.replace(tag,b'<FractionalModelTime>1</FractionalModelTime>'+tag)
        ini.write_bytes(data)
    cases=inputs(b,profile)
    for name in files[1:3]:
        t=read(d/name)
        comp=t.find('Model/Components')
        assert {n.tag for n in comp if n.get('Class')=='NArticleNeuron'}==set(cases)
        stim=b['cases'][0]['stimulus']
        setp(comp.find('PGenerator'),Frequency=stim['frequency'],Delay=stim['start'])
        for uid,c in cases.items():
            n=comp.find(uid)
            assert c['stimulus']==stim
            for key in ['Ns','Nd','Nsyn','Mode']:
                assert int(n.findtext('Parameters/'+key))==c[key]
            setp(n,Gain=c['Gain'],**c['properties'])
        save(d/name,t)
    return cases

def archive(g,hz):
    loc=dest/'Common64' if hz==64000 else dest
    f=loc/(g+'.npz') if hz==64000 else loc/'Cpp'/f'{g}-{hz}.npz'
    logs=rows(loc/('Runs.csv' if hz==64000 else 'CppRuns.csv'))
    with np.load(f) as raw:data=dict(raw)
    assert [r['sha256'] for r in logs if r['group']==g and int(r['Hz'])==hz]==[digest(data)]*2
    return data

def sha(a):
    return hashlib.sha256(a.tobytes()).hexdigest()

def collect(work):
    out.mkdir(exist_ok=True)
    records=[]
    app=hashlib.sha256(exe.read_bytes()).hexdigest()
    for b in batches:
        g=b['group']
        for hz in rates:
            old=archive(g,hz)
            for profile in ('C2','C3'):
                for trial in [1,2]:
                    d=work/g/f'{profile}-{hz}-{trial}'
                    cells=configure(d,b,profile,hz)
                    raw=capture(exe,d,round(hz*b['stop_s']),in_memory=True)
                    for key in ('clock','PGenerator.Output'):
                        np.testing.assert_array_equal(raw[key],old[key])
                    for uid,c in cells.items():
                        x=raw[uid+'.Output']
                        y=old[c['id']+'.Output']
                        np.testing.assert_array_equal(x,y,err_msg=str((g,uid,profile,hz)))
                        records.append([g,uid,profile,hz,trial,len(x),sha(x),sha(y),sha(raw['PGenerator.Output']),app])
                    print(g,hz,profile,trial,flush=True)
    table(target+'/Replay','group case profile Hz trial samples project_sha256 experiment_sha256 input_sha256 console_sha256',records)

if __name__=='__main__':collect(Path(sys.argv[1]).resolve())
