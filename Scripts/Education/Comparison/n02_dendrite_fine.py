"""One finer C++ grid and all pairwise waveforms for the eight N02 dendrite tests."""
from n02_dendrites import *
from midpoint import store_pair

target='Results/N02-dendrites/Fine'
folder=root/target
grid=json.loads((folder/'Grid.json').read_text(encoding='utf-8'))
batches=json.loads(spec.read_text())['batches']
rate=grid['Hz']
fine_batches=grid['batches']
assert grid['parent']==spec.relative_to(root).as_posix()
assert fine_batches==[dict(b,hz=[rate]) for b in batches]
assert grid['FractionalModelTime']==1 and grid['matlab_mode']=='A_fine'


def setup(d,b):
    prepare(d,b,rate)
    tree=read(d/'Model_00.xml')
    comp=tree.find('Model/Components')
    for i,c in enumerate(b['cases']):
        for j,t in enumerate(c['stimulus']['start_s']):
            setp(comp.find(f'A{i:02d}P{j:02d}'),Delay=(round(rate*t)-grid['delay_advance_ticks'])/rate)
    store_pair(tree,d)
    f=d/'project.ini'
    buf=f.read_bytes()
    tag=b'<MaxCalculationModelTime>'
    assert buf.count(tag)==1 and b'FractionalModelTime' not in buf
    f.write_bytes(buf.replace(tag,b'<FractionalModelTime>1</FractionalModelTime>'+tag))

def record(d,b):
    setup(d,b)
    count=round(b['stop_s']*rate)
    a=capture(exe,d,count,in_memory=True)
    t=a['clock'][:,0]
    assert np.max(abs(t-(np.arange(count)+1)/rate))<1e-10
    for c in b['cases']:
        uid=c['id']
        inputs=a['Mux'+uid+'.OutputMatrixData']
        assert inputs.shape==(count,c['Nsyn'])
        for col,start in zip(inputs.T,c['stimulus']['start_s']):
            expected=np.zeros(count)
            pos=round(start*rate)
            expected[pos:pos+round(rate*c['stimulus']['width'])]=1
            assert np.array_equal(col,expected),(uid,start,np.flatnonzero(col)[:3])
        assert not a[uid+'.Output'][:,1].any() and not a['N'+uid+'.LTZone.Output'].any()
    return a

def checksum(data):
    h=hashlib.sha256()
    for k in sorted(data):
        h.update(k.encode())
        h.update(data[k].tobytes())
    return h.hexdigest()

def collect(work):
    folder.mkdir(exist_ok=True,parents=True)
    version=digest(exe)
    records=[]
    for b in fine_batches:
        group=b['group']
        for trial in (1,2):
            d=work/group/str(trial)
            marker=d/'done.json'
            if marker.exists():
                row=json.loads(marker.read_text())
                assert row[:4]==[group,rate,trial,version]
            else:
                data=record(d,b)
                row=[group,rate,trial,version,checksum(data),len(data),len(data['clock'])]
                if trial==1:np.savez_compressed(folder/(group+'.npz'),**data)
                marker.write_text(json.dumps(row))
            if trial==1:first=row
            else:assert first[3:]==row[3:]
            records.append(row)
            print(*row[:3],flush=True)
        table(target+'/Runs','group Hz trial console_sha256 numeric_sha256 signals samples',records)
if __name__=='__main__':collect(Path(sys.argv[1]).resolve())
