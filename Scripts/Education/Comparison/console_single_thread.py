"""Regression for --start-calc with EnginesMode 0 and 1 on private Fig5 copies."""
import hashlib, csv, shutil, subprocess, sys, re, psutil
from native import samples,Path,read,save
from time import monotonic

def prepare(d,threaded,calc,hz):
    d.mkdir(parents=True)
    src=samples/'Article2022/Fig5'
    raw=(src/'project.ini').read_bytes().replace(b'<DebugModeFlag>1',b'<DebugModeFlag>0')
    raw=raw.replace(b'<EnginesMode>1',b'<EnginesMode>%d'%threaded).replace(b'<NumEngines>1',b'<NumEngines>%d'%len(hz))
    block=re.search(rb'<00>.*?</00>',raw,re.S)[0]
    blocks=[]
    for i,rate in enumerate(hz):
        key=('%02d'%i).encode()
        part=block.replace(b'<00>',b'<'+key+b'>').replace(b'</00>',b'</'+key+b'>').replace(b'_00.xml',b'_'+key+b'.xml')
        part=re.sub(rb'TimeStep>\d+</',b'TimeStep>%d</'%rate,part)
        part=part.replace(b'<CalculationMode>1',b'<CalculationMode>%d'%calc)
        blocks.append(part)
        for name in ['Model','Parameters']:
            doc=read(src/(name+'_00.xml'))
            doc.find('Model/Components/Recorder/Parameters/SavePath').text='Trace'+str(i)
            save(d/(name+'_%02d.xml'%i),doc)
    (d/'project.ini').write_bytes(raw.replace(block,b'\r\n'.join(blocks)))
    (d/'Interface.xml').write_bytes((src/'Interface.xml').read_bytes())

def test(d,exe,threaded,calc,hz,limit):
    prepare(d,threaded,calc,hz)
    args=[str(exe),'-c',str(d/'project.ini'),'-s','-t','0.125','-S','-x']
    start=monotonic()
    with (d/'console.log').open('wb') as f, subprocess.Popen(args,cwd=exe.parent,stdout=f,stderr=subprocess.STDOUT,
          creationflags=subprocess.CREATE_NO_WINDOW) as p:
        identity=psutil.Process(p.pid)
        stamp=identity.create_time()
        try:rc=p.wait(timeout=limit)
        except subprocess.TimeoutExpired:
            if (p.poll() is None and identity.is_running() and p.pid==identity.pid and
                Path(identity.exe()).samefile(exe) and stamp==identity.create_time()):
                p.terminate()
                p.wait()
            return 'timeout',[]
    assert rc==0,(d,rc)
    rows=[]
    for i,rate in enumerate(hz):
        files=sorted((d/('Trace'+str(i))).rglob('*.Output.txt'))
        assert len(files)==3,(d,files)
        for p in files:
            lines=p.read_text().splitlines()
            rows.append([i,rate,p.name,len(lines),lines[-1].split()[1],hashlib.sha256(p.read_bytes()).hexdigest()])
    print(d.name,round(monotonic()-start,2),[(r[0],r[3],r[4]) for r in rows[::3]],flush=True)
    return 'ok',rows

def run(base,old,new):
    report=[]
    for version,exe,threaded,calc,rates in [
            ('before',old,0,3,[2000]),('before',old,1,3,[2000,4000]),
            *[('after',new,t,c,hz) for t in (0,1) for c in (1,3) for hz in ([2000],[2000,4000])],
            ('after',new,0,2,[2000,4000]),('after',new,0,3,[4000,2000])]:
        name=f'{version}-{threaded}-{calc}-'+'-'.join(map(str,rates))
        result,rows=test(base/name,exe,threaded,calc,rates,8 if version=='before' and not threaded else 30)
        fingerprint=hashlib.sha256(exe.read_bytes()).hexdigest()
        if result=='timeout':
            assert version=='before' and threaded==0
            report.append([name,result,fingerprint,'','','','','',''])
            continue
        assert version!='before' or threaded==1, 'Expected legacy single-thread timeout'
        if version=='before' and threaded==1:reference={(r[1],r[2]):r[5] for r in rows}
        for row in rows:
            _,rate,signal,n,last,digest=row
            assert n==rate//8 and abs(float(last)-(n-1)/rate)<1e-12,(name,row)
            assert digest==reference[rate,signal],(name,row)
            report.append([name,result,fingerprint,*row])
        with Path('Docs/Audit/Branch-History/Console-Single-Thread.csv').open('w',encoding='utf-8-sig',newline='') as f:
            csv.writer(f,lineterminator='\n').writerows([['case','status','exe_sha256','channel','Hz','signal','rows','last_s','sha256'],*report])

def original_project(base,exe):
    from native import execute
    src=Path('Bin/Configs/!OldConfigs/OldExperiments/IzhikevichTest')
    report=Path('Docs/Audit/Branch-History')
    d=base/'IzhikevichTest'
    shutil.copytree(src,d)
    with (report/'Configuration-Decisions.csv').open(encoding='utf-8-sig') as f:
        rows=[r for r in csv.DictReader(f) if Path(r['project']).parent.name==src.name and r['action']=='restore']
    assert rows
    results=[]
    for cycle in range(1,4):
        ini=(d/'project.ini').read_bytes()
        assert b'<EnginesMode>0<' in ini and b'<CalculationMode>2<' in ini
        log=d/f'cycle{cycle}.log'
        execute(exe,d,['-s','-t','0.04','-S','-x'],log)
        assert not any(line.startswith(b'E') for line in log.read_bytes().splitlines())
        for r in rows:
            name=Path(r['project']).name
            val,=read(d/name).getroottree().xpath(r['xpath'])
            assert float(val.text)==float(r['repaired'])
            results.append([cycle,name,r['xpath'],r['repaired'],val.text])
    with (report/'Console-Izhikevich.csv').open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([['cycle','file','xpath','expected','saved'],*results])
    print(len(results),'checks')

if __name__=='__main__':
    base,old,new=(Path(x).resolve() for x in sys.argv[1:])
    run(base,old,new)
    original_project(base,new)
