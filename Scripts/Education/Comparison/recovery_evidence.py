"""Cross-check Release recorder files against the fixed-tick research replay."""
from verified_map import rows, docs, samples, require
from campaign import np, hashlib, Path, sys, table


def digest(a):
    return hashlib.sha256(a.tobytes()).hexdigest()


def export(base):
    destinations=docs/'Reference-Neuron/Signals'
    destinations.mkdir(exist_ok=True)
    records=rows('Reference-Neuron/Recovery.csv')
    previous={(r['project'],r['key']):r for r in rows('Results/Wiring-Replay.csv') if r['cycle']=='0'}
    require(len(previous)==146,'fixed-tick coverage')
    rates={r['project']:int(r['Hz']) for r in rows('Verified-Map.csv')}
    require(set(rates)=={r['project'] for r in records},'project set')
    summary=[]
    for project,hz in sorted(rates.items()):
        group,name=project.split('/')
        article=group=='Article2022'
        folder=base/('' if article else 'recorded')/name
        signals={}
        checked=0
        project_rows=[r for r in records if r['project']==project]
        duration,={float(r['duration_s']) for r in project_rows}
        n,={int(r['samples']) for r in project_rows}
        nominal=round(hz*duration)
        ini=(samples/project/'project.ini').read_bytes()
        fractional=b'<FractionalModelTime>1</FractionalModelTime>' in ini
        step=1/hz if fractional else (1000000//hz)*1e-6
        require((n-1)*step<duration and n*step>=duration-1e-12,project)
        for r in project_rows:
            key=Path(r['signal']).stem
            require(key not in signals,key)
            for i,build in enumerate(['old_console','new_console']):
                path=folder/str(i)
                require((path/'verified').read_text()==r[build],path)
                x=np.loadtxt(path/r['signal'],ndmin=2)
                require(x.shape==(n,int(r['columns'])) and digest(x)==r['shared_sha256'],key)
                require(np.array_equal(x[:,0],np.arange(n)),key)
                require(np.max(abs(x[:,1]-x[:,0]*step))<1e-10,key)
            signals[key]=x[:,2:]
        for key,x in signals.items():
            if article:
                if key=='PGenerator.Output':continue
                x=np.column_stack([signals['PGenerator.Output'][:,0],x])
            q=previous.pop((name,key))
            require(int(q['samples'])==nominal,key)
            x=x[:nominal]
            if int(q['values'])==nominal:x=x[:,0]
            require(x.size==int(q['values']) and digest(x)==q['current_sha256'],(project,key))
            checked+=1
        # Preserve the measured time column once per project, without rounding it.
        clock=np.loadtxt(folder/'1'/project_rows[0]['signal'],usecols=(0,1),ndmin=2)
        result=destinations/(name+'.npz')
        np.savez_compressed(result,tick_clock=clock,**signals)
        with np.load(result,allow_pickle=False) as archive:
            for r in project_rows:
                data=archive[Path(r['signal']).stem]
                require(digest(np.column_stack([archive['tick_clock'],data]))==r['shared_sha256'],r['signal'])
        summary.append([project,hz,step*1e6,duration,nominal,n,n-nominal,len(signals),checked,
                        hashlib.sha256(result.read_bytes()).hexdigest()])
    require(not previous and len(summary)==29,len(previous))
    table('Reference-Neuron/Clocks','project Hz clock_step_us duration_s fixed_ticks release_ticks extra_ticks signals fixed_checks npz_sha256',summary)


def verify_saved():
    # Offline verification does not require the private launch folders.
    recorded=rows('Reference-Neuron/Recovery.csv')
    clocks=rows('Reference-Neuron/Clocks.csv')
    require(len(clocks)==len({r['project'] for r in clocks})==29,'clocks')
    lookup={(r['project'],Path(r['signal']).stem):r for r in recorded}
    require(len(lookup)==len(recorded)==155,'duplicate or missing output')
    for row in clocks:
        project=row['project']
        file=docs/'Reference-Neuron/Signals'/(project.split('/')[-1]+'.npz')
        require(hashlib.sha256(file.read_bytes()).hexdigest()==row['npz_sha256'],project)
        with np.load(file,allow_pickle=False) as archive:
            tick=archive['tick_clock']
            require(tick.shape==(int(row['release_ticks']),2),project)
            require(np.array_equal(tick[:,0],np.arange(len(tick))),project)
            require(np.max(abs(tick[:,1]-tick[:,0]*float(row['clock_step_us'])*1e-6))<1e-10,project)
            for key in set(archive.files)-{'tick_clock'}:
                signals=np.column_stack([tick,archive[key]])
                control=lookup.pop((project,key))
                require(digest(signals)==control['shared_sha256'] and np.isfinite(signals).all(),key)
    require(not lookup,'unverified signals')


if __name__=='__main__':
    if len(sys.argv)>1:export(Path(sys.argv[1]))
    verify_saved()
