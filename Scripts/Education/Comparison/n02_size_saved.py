"""Test the saved N02Size model and isolate the feedback coefficient."""
from n02_rate_saved import instrument, freq, capture, exe, np, read, save, table, root, Path, sys, json, shutil
base=Path(sys.argv[1]).resolve()
src=Path('Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/N02Size')
batch=next(b for b in json.loads(freq.description.read_text())['batches'] if b['group']=='FF20')
template=base/'template'
freq.prepare(template,batch,8000)
folder='Results/N02-frequency/SizeSaved'
out=root/folder
out.mkdir(parents=True,exist_ok=True)
keys=[('PGenerator','Output'),('NL1.LTZone','Output'),('L1','Signal'),('NL4.LTZone','Output'),('L4','Signal')]
rows=[]
all_runs={}
for mode in ('saved','equal17','equal09'):
    for trial in (1,2):
        d=base/mode/str(trial)
        shutil.copytree(src,d)
        if mode!='saved':
            for name in ['Model_00.xml','Parameters_00.xml']:
                tree=read(d/name)
                for tag,n in [('FeedbackCoefficient',2),('FeedbackGain',11)]:
                    props=list(tree.iter(tag))
                    assert len(props)==n,(name,tag,len(props))
                    for q in props:q.text='1.7' if mode=='equal17' else '0.9'
                save(d/name,tree)
        instrument(d,template,keys)
        raw=capture(exe,d,5600,in_memory=True)
        for obj,prop in keys:
            k=mode+'_'+obj+'.'+prop
            v=raw[obj+'.'+prop][:,0]
            assert np.array_equal(v,all_runs.setdefault(k,v)) and np.all(np.isin(v,[0,1]))
            ticks=np.flatnonzero(np.diff(v,prepend=0)>0)
            if obj=='PGenerator':
                assert len(ticks)==1 and sum(v)==8
                onset=ticks[0]
            assert min(ticks)>=onset
            rows.append([mode,trial,obj,len(ticks),ticks[0],ticks[-1],(ticks[0]-onset)/8,(ticks[-1]-onset)/8])
            if trial==1: print(rows[-1],flush=True)
for mode,keep in [('equal17','L1'),('equal09','L4')]:
    for obj,prop in keys:
        if keep in obj or obj=='PGenerator':
            assert np.array_equal(all_runs[mode+'_'+obj+'.'+prop],all_runs['saved_'+obj+'.'+prop])
table(folder+'/Responses','mode trial source count first_tick last_tick first_ms last_ms',rows)
np.savez_compressed(out/'Signals.npz',**all_runs)
