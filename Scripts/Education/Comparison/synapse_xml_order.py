"""Check actual XML overlays on private copies of the CSNMMethods sample."""
from n02_rate_saved import instrument, freq, capture, exe, np, read, root, Path, sys, json, shutil
from campaign import save
import csv
import hashlib
import itertools

source = Path('Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/CSNMMethods')
base = Path(sys.argv[1]).resolve()
base.mkdir()
dest = root.parent/'Branch-History'
template = base/'template'
batch = next(b for b in json.loads(freq.description.read_text())['batches'] if b['group']=='FF20')
freq.prepare(template,batch,8000)
synapse = 'Sequential.Dendrite1_1.ExcSynapse1'
names = ('Resistance','UsePresynapticInhibition','InhibitionCoeff')
keys = [('PGenerator','Output'), (synapse,'Output'), ('Sequential.LTZone','OutputPotential')]


def configure(d, order, enabled):
    shutil.copytree(source,d)
    for file, seq, values in [
        ('Model_00.xml', order[::-1], ('86000000',str(1-enabled),'0.5')),
        ('Parameters_00.xml', order, ('20000000',str(enabled),'1.5'))]:
        t = read(d/file)
        group = t.find('Model/Components/'+synapse.replace('.', '/Components/')+'/Parameters')
        for index in seq:
            node = group.find(names[index])
            node.text = values[index]
            group.append(node)
        save(d/file,t)
        check = read(d/file).find('Model/Components/'+synapse.replace('.', '/Components/')+'/Parameters')
        assert [e.tag for e in check][-3:] == [names[i] for i in seq]
    instrument(d,template,keys)


def expected(u, enabled):
    rho = 0.
    result = []
    for value in u:
        rho += (value-rho)/(8 if value > 0 else 40)
        result.append(rho*(6*(1-1.5*rho) if enabled else 1)/2e7)
    return np.array(result)


rows = []
first = {}
for enabled in (0,1):
    for order in itertools.permutations(range(3)):
        label = ''.join(map(str,order))
        for trial in (1,2):
            d = base/str(enabled)/label/str(trial)
            configure(d,order,enabled)
            raw = capture(exe,d,8000,in_memory=True)
            data = np.column_stack([raw[obj+'.'+prop][:,0] for obj,prop in keys])
            u,g,p = data.T
            assert np.all(np.isin(u,[0,1])) and u.sum()==8
            error = max(abs(g-expected(u,enabled)))
            print(enabled,label,trial,error,max(g),flush=True)
            assert error < 1e-19 and np.ptp(p)>0
            assert np.array_equal(first.setdefault(enabled,data),data)
            rows.append([enabled,label,trial,len(g),int(np.argmax(u)),max(g),error,
                         hashlib.sha256(data.tobytes()).hexdigest()])
assert np.array_equal(first[0][:,0],first[1][:,0])
assert all(not np.array_equal(first[0][:,i],first[1][:,i]) for i in (1,2))
np.savez_compressed(dest/'Synapse-XML-Traces.npz',off=first[0],on=first[1])
with (dest/'Synapse-XML.csv').open('w',encoding='utf8',newline='') as f:
    w = csv.writer(f,lineterminator='\n')
    w.writerow('enabled order trial samples first_tick peak_S max_error_S traces_sha256'.split())
    w.writerows(rows)
