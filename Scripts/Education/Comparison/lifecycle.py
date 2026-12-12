from campaign import *
import shutil

def probe(d):
    cases=[dict(id=name,Ns=ns,Nd=nd,Nsyn=k,Mode=mode,Gain=1) for name,ns,nd,k,mode in
           [('IaF',1,0,1,2),('One',1,0,1,1),('Multi',2,2,1,1),('Ten',1,3,10,1)]]
    assemble(d,'Probe',2000,cases,detail=True)
    tsv=d/'values.tsv'
    execute(exe,d,[],d/'probe.log',dict(os.environ,NMSDK_EDUCATION_PROBE=str(tsv),NMSDK_EDUCATION_HZ='2000'))
    rows=list(csv.reader(tsv.read_text(encoding='cp1251',errors='replace').splitlines(),delimiter='\t',quoting=csv.QUOTE_NONE))
    assert len(rows)>200 and any(r[0]=='tick202' for r in rows)
    table('Parameters/Parameter-Lifecycle','stage component class property value',rows[1:])
    for stage,key,cl,p,v in rows:
        if stage=='tick200' and key in ('Model.NIaF.Soma1.ExcChannel','Model.NTen.Dendrite1_3.ExcChannel','Model.NTen.Dendrite1_3.ExcSynapse9','Model.NIaF.LTZone'):
            print(key,p,v)

def gui(base,key,case):
    d=base/key
    assemble(d,key,8000,[case],detail=False)
    # Keep the generated input, independent of the GUI's machine-specific history.
    copy=base/'Inputs'/key
    copy.mkdir(parents=True,exist_ok=False)
    for path in d.iterdir():shutil.copyfile(path,copy/path.name)
    env=dict(os.environ,QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR=str(exe.parent/'lib/fonts'),NMSDK_EDUCATION_CAPTURE=str(d))
    snapshots=[]
    def params():
        tree=read(d/'Model_00.xml').getroottree()
        return {tree.getpath(e):float(e.text.replace(",", ".")) for e in tree.iter() if e.text and e.get('Type') in ('d','f','double','float','int','bool','b','i') and e.text.strip().lower() not in ('true','false')}
    before=params()
    for i in range(3):
        execute(exe,d,['-s','-t','0.001','-S','-x'],d/f'cycle{i}.log')
        values=params()
        for k,v in before.items():
            if k.endswith(('/Coord','/CalcTime')):continue
            if values.get(k)!=v:print(key,i,k,v,values.get(k))
        snapshots.append(values)
        before=values
    assert snapshots[0]==snapshots[1]==snapshots[2]
    print(key,'cycles',len(before))
    for i in (0,1):
        if not i:env['NMSDK_EDUCATION_SAVE_COPY']='1'
        else:env.pop('NMSDK_EDUCATION_SAVE_COPY')
        execute(exe.with_name('NeuroModeler.exe'),d,[] if not i else ['-s','-t','0.2'],d/f'gui{i}.log',env)
        assert (d/'scheme1.png').exists()
    target=root/'Screenshots'
    target.mkdir(exist_ok=True,parents=True)
    for pic in d.glob('*.png'):
        print(pic.name,pic.stat().st_size)
        shutil.copyfile(pic,target/(key+'-'+pic.name))
def screens(base):
    for name,tag in [('Elements','Single'),('Fig5','IaF'),('N03F25','Slow')]:
        case=next(c for b in json.loads(spec.read_text())['batches'] if b['group']==name for c in b['cases'] if c['id']==tag)
        gui(base,tag+'Comparison',case)
if __name__=='__main__':globals()[sys.argv[1]](Path(sys.argv[2]).resolve())
