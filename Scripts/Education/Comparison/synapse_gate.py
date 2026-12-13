"""Compare presynaptic inhibition laws on private copies of the CSNMMethods sample."""
from n02_rate_saved import instrument, freq, capture, exe, np, read, root, Path, sys, json, shutil
from campaign import save
import csv
import hashlib
import itertools

source = Path('Bin/Configs/SpikeSamples/NM-Neurons/ModelComparison/CSNMMethods')
synapse = 'Sequential.Dendrite1_1.ExcSynapse1'
from native import setp
keys = [('PGenerator','Output'), (synapse,'Output'), ('Reference','Conductance'),
        ('Reference','Transmitter'), ('Sequential.LTZone','OutputPotential')]


def run(folder, k, clip, template, hz=8000, immediate=False, fractional=False, delay=None, period_ms=None):
    shutil.copytree(source,folder)
    ini = folder/'project.ini'
    ini.write_bytes(ini.read_bytes().replace(b'TimeStep>8000<', f'TimeStep>{hz}<'.encode()))
    if fractional:
        tag = b'<MaxCalculationModelTime>'
        raw = ini.read_bytes()
        assert raw.count(tag)==1 and b'<FractionalModelTime>' not in raw
        ini.write_bytes(raw.replace(tag,b'<FractionalModelTime>1</FractionalModelTime>'+tag))
    for name in ('Model_00.xml','Parameters_00.xml'):
        path = folder/name
        tree = read(path)
        graph = tree.find('Model/Components')
        if period_ms is not None:
            assert immediate and period_ms in (2,5,10,20)
            setp(graph.find('PGenerator'), Frequency=1000./period_ms)
        if delay is not None:
            assert not immediate
            setp(graph.find('PGenerator'), Delay=delay)
        if immediate:
            setp(graph.find('PGenerator'), Delay=0.)
        node = graph.find(synapse.replace('.', '/Components/'))
        setp(node, Resistance=2e7, UsePresynapticInhibition=True,
             InhibitionCoeff=k, UseClippedInhibition=clip)
        setp(graph.find('Reference'), SynapseResistance=2e7, UsePresynapticInhibition=True,
             InhibitionCoeff=k, IntegrationMethod=1, Substeps=1, LocateEvents=False,
             LocateConductanceCuts=False, EnableSpikeGeneration=False)
        save(path,tree)
    instrument(folder,template,keys)
    ticks = hz//25 if immediate else hz
    if period_ms is not None:
        ticks = 2*hz*period_ms//1000
    raw = capture(exe,folder,ticks,in_memory=True)
    return np.column_stack([raw[obj+'.'+prop][:,0] for obj,prop in keys])


def expected(u, k, clip):
    rho = 0.
    result = []
    for value in u:
        rho += (value-rho)/(8 if value > 0 else 40)
        gate = 1-k*rho
        if gate < 0:
            gate = 0 if clip or not value else .05*min(1.,2/k)
        result.append((rho,4*k*gate*rho/2e7))
    return np.array(result).T


if __name__ == '__main__':
    base = Path(sys.argv[1]).resolve()
    base.mkdir()
    dest = root.parent/'Branch-History'
    template = base/'template'
    batch = next(b for b in json.loads(freq.description.read_text())['batches'] if b['group']=='FF20')
    freq.prepare(template,batch,8000)
    rows = []
    traces = {}
    for k in (1.5,2.,3.):
        for clip in (False,True):
            label = ('clip' if clip else 'original') + str(int(k*10))
            for trial in (1,2):
                data = run(base/label/str(trial), k, clip, template)
                u,p,a,rho,v = data.T
                assert np.all(np.isin(u,[0,1])) and u.sum()==8
                start = int(np.argmax(u))
                r,g = expected(u,k,clip)
                err = max(abs(p-g))
                diff = abs(p-a)
                bad = np.flatnonzero(diff>1e-19)
                print(label,trial,err,max(abs(r-rho)),len(bad),max(diff),flush=True)
                assert max(abs(r-rho)) < 1e-14 and err < 1e-19
                assert max(abs(a-expected(u,k,True)[1])) < 1e-19
                expected_ticks = np.flatnonzero((k*r>1) & (u>0)) if not clip else []
                assert np.array_equal(bad, expected_ticks)
                assert np.array_equal(traces.setdefault(label,data),data)
                rows.append([k,int(clip),trial,start,len(bad),int(bad[0])-start if len(bad) else '',
                             max(diff),err,hashlib.sha256(data.tobytes()).hexdigest()])
        legacy, clipped = list(traces.values())[-2:]
        assert np.array_equal(legacy[:,[0,2,3]],clipped[:,[0,2,3]])
        assert np.array_equal(legacy,clipped) == (k==1.5)
    np.savez_compressed(dest/'Synapse-Gate.npz',**traces)
    with (dest/'Synapse-Gate.csv').open('w',encoding='utf8',newline='') as f:
        w = csv.writer(f,lineterminator='\n')
        w.writerow('k clipped trial front_tick different_ticks first_offset_ticks max_delta_S max_native_error_S traces_sha256'.split())
        w.writerows(rows)
