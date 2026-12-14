"""Isolate model clock mode from generator delay in the synapse experiment."""
from synapse_gate import run, freq, Path, sys, json, np, exe, hashlib, csv, root

dest = root/'Convergence/Synapse'
base = Path(sys.argv[1]).resolve()
base.mkdir()
batch = next(b for b in json.loads(freq.description.read_text())['batches'] if b['group']=='FF20')
binary = hashlib.sha256(Path(exe).read_bytes()).hexdigest()
rows = []
archive = {}
for hz in (64000,32000,16000,8000,4000,2000):
    template = base/str(hz)/'template'
    freq.prepare(template,batch,hz)
    delayed = np.load(dest/f'D{hz}.npz')['30']
    immediate = np.load(dest/f'C{hz}.npz')['30']
    matlab = np.loadtxt(dest/f'M{hz}.csv.gz',delimiter=',')
    for precise,delay in [(True,.96),(False,.9599875),(True,.9599875),(False,.96)]:
        if hz!=64000 and delay!=.96:
            continue
        label = f'H{hz}_F{int(precise)}_D{int(delay==.96)}'
        for trial in (1,2):
            d = base/label/str(trial)
            data = run(d,3.,True,template,hz,fractional=precise,delay=delay)
            clock = np.loadtxt(d/'trace.tsv',skiprows=1,usecols=1)
            t = np.arange(1,hz+1)/hz
            expected = t if precise else np.arange(1,hz+1)*(1000000//hz)/1e6
            assert np.max(abs(clock-expected))<1e-12
            x = np.column_stack([clock,data])
            assert archive.setdefault(label,x).tobytes()==x.tobytes()
            active = np.flatnonzero(data[:,0])
            aligned = np.array_equal(data[:,0],matlab[:-1,1])
            print(label,trial,len(active),active[:1],aligned,flush=True)
            if precise:
                assert aligned and np.array_equal(data[-len(immediate):,:4],immediate[:,:4])
                error = max(abs(data[:,1]-matlab[1:,4]/.07))
                assert error<1e-19
            else:
                error = ''
                if delay!=.96:
                    assert np.array_equal(data,delayed)
            rows.append([hz,int(precise),delay,trial,clock[-1],len(active),active[0] if active.size else '',
                         int(aligned),error,hashlib.sha256(x.tobytes()).hexdigest(),binary])
np.savez_compressed(dest/'ClockControl.npz',**archive)
with (dest/'ClockControl.csv').open('w',encoding='utf8',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow('Hz fractional delay_s trial end_clock_s active_ticks first_tick same_input max_error_S traces_sha256 console_sha256'.split())
    w.writerows(rows)
