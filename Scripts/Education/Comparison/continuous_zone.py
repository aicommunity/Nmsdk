"""Independent pulse response at the low-threshold zone of continuous neurons."""
from registry_lifecycle import make,Path,sys,read,save,root,csv,hashlib,exe,execute,table
from campaign import load,np

def inject(folder,source):
    make(folder)
    for name in ('Model_00.xml','Parameters_00.xml'):
        model=read(folder/name)
        cells=model.find('Model/Components')
        actual=read(source/name)
        cell=actual.find('Model/Components/Cell')
        kind=cell.find('Components/LTZone').get('Class')
        cells.replace(cells.find('Cell'),cell)
        links=model.find('Model/Links')
        if links is not None:
            # Replace only the generator inputs. Preserve links to the feedback signal.
            inp=links[0].find('Connector')
            inp.text='Cell.LTZone'
            inp.set('Name','Inputs')
            out=links[1].find('Item')
            out.text='Cell.LTZone'
            out.set('Name','OutputPotential')
            for edge in list(actual.find('Model/Links')):
                for c in edge.findall('Connector'):
                    if (c.text,c.get('Name'))==('Cell.LTZone','Inputs'):edge.remove(c)
                if edge.findall('Connector'):links.append(edge)
            links.set('Size',str(len(links)))
        save(folder/name,model)
    return kind

def run(base,out):
    with (root/'Native-PulseLib/Model-Variants.csv').open(encoding='utf-8-sig') as file:
        keys=[r['registration'] for r in csv.DictReader(file)
              if r['generator'] in ('NContinuesLTZone','NContinuesSimpleLTZone')]
    assert len(keys)==7
    sha=hashlib.sha256(exe.read_bytes()).hexdigest()
    rows=[]
    for key in keys:
        d=out/key
        kind=inject(d,base/key/'project')
        assert kind in ('NCLTZone','NCSimpleLTZone')
        for n in range(1,4):
            execute(exe,d,['-s','-t','0.14','-S','-x'],d/f'run{n}.log')
            pulse=load(d,'PGenerator.Output')[:280]
            y=load(d,'Cell.LTZone.OutputPotential')[:280]
            assert len(y)==len(pulse)==280 and np.array_equal(y[:,:2],pulse[:,:2])
            x=pulse[:,2]
            expected=np.tanh(x) if kind=='NCLTZone' else x
            assert np.array_equal(np.flatnonzero(x),[200,201])
            error=max(abs(y[:,2]-expected))
            assert error<1e-14,(key,n,error,np.flatnonzero(y[:,2]))
            digest=hashlib.sha256(y.astype('<f8').tobytes()).hexdigest()
            if n==1:first=digest
            assert digest==first
            rows.append([key,kind,n,len(y),max(x),max(y[:,2]),error,digest,sha])
            print(*rows[-1][:-2],flush=True)
    table('Native-PulseLib/Continuous-Zones','registration zone cycle samples input_max potential_max_au max_abs_error_au series_sha256 exe_sha256',rows)

if __name__=='__main__':run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
