"""Isolated Windows offscreen checks. Use probe.py BUILD --lab after building NeuroModeler."""
from worker import *
build=Path(sys.argv[1]).resolve()
mode,label=sys.argv[2:4]
qt=Path(os.environ.get('QT_ROOT','C:/Qt/5.15.2/msvc2019_64'))
def test(job,scale=1,width=1366,height=725,lang='ru',dark=False,font=False):
    path=build/label/str(job)
    path.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,PATH=str(qt/'bin')+os.pathsep+os.environ['PATH'],QT_QPA_PLATFORM='offscreen',
        QT_PLUGIN_PATH=str(qt/'plugins'),QT_QPA_FONTDIR='C:/Windows/Fonts',QT_SCALE_FACTOR=str(scale),LAYOUT_FIXED_SCALE='1',
        LAB_MODE=mode,LAB_WIDTH=str(round(width/scale)),LAB_HEIGHT=str(round(height/scale)),LAB_JOB=str(job),LAB_JOBS='3',
        NMSDK_TRAINING_LANGUAGE=lang,NMSDK_LAB_HOME=str(path),NMSDK_LAB_TEST='1',NMSDK_LAB_ASSETS=str(lab))
    if job in (0,3,4,7):env.update(LAB_COMPACT="1")
    if dark:env.update(LAB_DARK='1')
    if font:env.update(LAB_FONT='1')
    log=path/'tests.log';log.write_text('')
    with (path/'process.log').open('wb') as out:
        command=[str(build/'runtime/Release/NeuronLabProbe.exe'),'--scenario','neuron-lab']
        if mode in ('sweeps','pairTiming'):
            import psutil
            with subprocess.Popen(command,env=env,cwd=build/'runtime/Release',stdout=out,stderr=out) as r:
                process=psutil.Process(r.pid)
                peak=0
                start=time.monotonic()
                while r.poll() is None:
                    if time.monotonic()-start>1400:
                        r.kill()
                        raise TimeoutError('NeuronLab sweeps')
                    try:peak=max(peak,process.memory_info().rss)
                    except psutil.NoSuchProcess:break
                    time.sleep(.025)
                r.wait()
                print('GUI peak RSS',peak)
                (path/'peak.txt').write_text(str(peak))
        else:
            r=subprocess.run(command,env=env,cwd=build/'runtime/Release',stdout=out,stderr=out,timeout=1400 if mode in ('matrix','sweep') else 240 if mode=='state-audit' else 170)
    text=log.read_text(encoding='utf8')
    print(job,r.returncode,text[-180:],flush=True)
    return r.returncode or any(line.startswith(('FAIL ','ERROR ','CLIP ')) for line in text.splitlines())
if mode=='names':
    cases=[(0,1),(1,1.5,1920,1080),(2,1.25,1540,900,'en',True),(3,2,1920,1080,'en')]
    codes=[test(*case) for case in cases]
    codes.append(any('PASS names' not in (build/label/str(case[0])/'tests.log').read_text(encoding='utf8') for case in cases))
elif mode=='table-headings':
    cases=[(0,1),(1,1.25,1540,900,'en',True),(2,1.5,1920,1080,'ru'),(3,2,1920,1080,'en')]
    with ThreadPoolExecutor(2) as pool:codes=list(pool.map(lambda a:test(*a),cases))
    codes.append(any('PASS table-headings' not in (build/label/str(case[0])/'tests.log').read_text(encoding='utf8') for case in cases))
elif mode in ('visual','catalog','diagram','hierarchy','switches','opening'):
    cases=[(0,1),(1,1.5,1920,1016),(2,1.25,1540,900,'en',True),(3,1.75,1920,1000,'ru',True),(4,2,1920,1080,'en'),(5,1,820,610,'ru',False,True),(6,1,1366,768,'ru',True),(7,1.5,1920,1080,'en',False)]
    if mode=='opening':cases.append((8,1,1858,1072,'ru'))
    with ThreadPoolExecutor(2) as pool:codes=list(pool.map(lambda a:test(*a),cases))
elif mode=='sweep':
    with ThreadPoolExecutor(3) as pool:codes=list(pool.map(test,range(3)))
elif mode=='state-audit':
    codes=[test(0)]
elif mode=='matrix':
    with ThreadPoolExecutor(3) as pool:codes=list(pool.map(test,range(3)))
    refs={row['id'].split('/')[-1]:row['sha'] for row in json.loads((root/'Docs/GUI/NeuronLab/checks.json').read_bytes()) if row['cycle']==0}
    out={}
    for f in (build/label).glob('*/tests.log'):
        for line in f.read_text(encoding='utf8').splitlines():
            if line.startswith("RESULT "):
                _,key,n,digest,*info=line.split()
                out[key]=dict(ticks=int(n),hash=digest,equal=digest==refs[key])
    (root/'Docs/GUI/NeuronLab/gui-checks.json').write_text(json.dumps(out,indent=2))
    print(len(out),[k for k in out if not out[k]['equal']])
    codes.append(len(out)!=68 or not all(v['equal'] for v in out.values()))
else:codes=[test(0)]
sys.exit(int(any(codes)))
