"""Remove only the first pulse and check the small-step limit on the same cells."""
from integrate_control import (setup,read,save,out,folder,table,labels,Path,sys,current,
                               cells,np,hashlib)
from buffered import capture


def prepare(d,hz,isolated):
    setup(d,hz)
    if isolated:
        for name in ('Model_00.xml','Parameters_00.xml'):
            doc=read(d/name)
            delay=doc.find('Model/Components/PGenerator/Parameters/Delay')
            assert float(delay.text)==.1
            delay.text='0.3'
            save(d/name,doc)


def collect(x,hz,isolated):
    keys=['PGenerator.Output',current,'NIaF.Soma1.ExcSynapse1.Output','NIaF.LTZone.OutputPotential',
          'NIaF.LTZone.Output','IaF.Output',*[k+'.U' for k in [*cells,'Equality']]]
    data=np.column_stack([x[k] for k in keys])
    assert data.shape==(round(.4*hz),len(labels))
    expected=np.zeros(len(data))
    for k in ([3*hz//10] if isolated else [hz//10,3*hz//10]):
        expected[k:k+hz//1000]=1.
    assert np.array_equal(data[:,0],expected),np.flatnonzero(data[:,0])
    if hz==32000 and not isolated:
        with np.load(out/f'{hz}.npz') as prev:assert np.array_equal(data,prev['data'][:,2:])
    return data


def run(exe,base):
    rows=[]
    for hz in [32000,64000,128000]:
        arrays={}
        for pattern in ['pair','single']:
            for trial in [1,2]:
                d=base/str(hz)/pattern/str(trial)
                prepare(d,hz,pattern=='single')
                data=collect(capture(exe,d,round(.4*hz),in_memory=True),hz,pattern=='single')
                if trial==1:arrays[pattern]=data
                else:assert arrays[pattern].tobytes()==data.tobytes()
                rows.append([hz,pattern,trial,len(data),hashlib.sha256(data.tobytes()).hexdigest(),
                             hashlib.sha256(exe.read_bytes()).hexdigest()])
                print(hz,pattern,trial,flush=True)
        np.savez_compressed(out/f'Isolation-{hz}.npz',columns=labels,**arrays)
    table(folder+'/Isolation-Runs','Hz pattern trial samples numeric_sha256 console_sha256',rows)


if __name__=='__main__':
    run(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).resolve())
