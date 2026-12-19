from worker import *
import psutil
build=Path(sys.argv[1]).resolve()
exe=build/'runtime/Release/NeuronLabBench.exe'
out=build/sys.argv[2]
out.mkdir()
results=[]
for name,steps,repeat in [('Fig5',3200,3),('N02Six',32259,1)]:
    folder=next(ini.parent for ini in files() if ini.parent.name==name)
    for it in range(repeat):
        for capture in [bool(it%2),not it%2]:
            target=out/f'{name}-{it}-{int(capture)}'
            copy(folder,target)
            env=dict(os.environ,LAB_BENCH=str(target),LAB_STEPS=str(steps))
            if capture:env['LAB_REGISTER']='1'
            start=time.monotonic()
            with (target/'test.log').open('wb') as log:
                p=subprocess.Popen([exe,'-c',target/'project.ini','--neuron-lab'],env=env,cwd=exe.parent,stdout=log,stderr=log)
                worker=psutil.Process(p.pid)
                peak=0
                while p.poll() is None:
                    try:peak=max(peak,worker.memory_info().rss)
                    except psutil.NoSuchProcess:break
                    time.sleep(.025)
            text=(target/'test.log').read_bytes()
            match=re.search(rb'BENCH (\d+) (\d+) ([\d.]+) (\d+)',text)
            assert match and not p.wait(),text[-260:]
            ticks,elapsed,sim,width=map(float,match.groups())
            row=dict(model=name,steps=int(ticks),rep=it,capture=capture,compute_ms=elapsed/1e6,time_s=sim,bytes=int(width*8*ticks),
                     peak_MiB=round(peak/2**20,2),wall=round(time.monotonic()-start,3))
            results.append(row)
            print(row,flush=True)
            (out/'measurements.json').write_text(json.dumps(results,indent=2))
(root/'Docs/GUI/NeuronLab/Performance.json').write_text(json.dumps(results,indent=2))
