from synapse_gate import run, freq, Path, sys, json, np
immediate = "--delayed" not in sys.argv
base = Path(sys.argv[1]).resolve()
batch = next(b for b in json.loads(freq.description.read_text())['batches'] if b['group']=='FF20')
for hz in (2000,4000,8000,16000,32000,64000):
    template = base/str(hz)/'template'
    if not template.exists():
        freq.prepare(template,batch,hz)
    for k in (1.5,2.,3.):
        folder = template.parent/str(int(k*10))
        for trial in (1,2):
            out = folder/f'{trial}.npy'
            if out.exists():
                data = np.load(out)
            else:
                data = run(folder/str(trial),k,True,template,hz,immediate=immediate)
                np.save(out,data)
            assert data.shape == (hz//25 if immediate else hz,5)
            if trial==1:
                first = data
            else:
                assert np.array_equal(data,first)
            print(hz,k,trial,np.argmax(data[:,0]),sum(data[:,0]),flush=True)
