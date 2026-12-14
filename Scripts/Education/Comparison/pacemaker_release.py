"""Replay autonomous cells on the ordinary console with XML save and resume."""
from pacemaker import *
from campaign import execute,load

def run(base):
    rows=[]
    for b in json.loads(protocol.read_text())['batches']:
        d=base/b['group']
        summed=b['group']=='PaceSize'
        prepare(d,b,8000,additive=summed)
        for cycle in range(1,4):
            execute(exe,d,['-s','-t','0.5','-S','-x'],d/f'cycle{cycle}.log')
            for c in b['cases']:
                uid=c['id']
                for file in ('Model_00.xml','Parameters_00.xml'):
                    model=read(d/file).find('Model/Components')
                    for key in ['SomaResistance','DendriteFeedbackDepth','AdditionalSomaNegativeOffset']:
                        saved=model.findtext(uid+'/Parameters/'+key)
                        assert float(saved)==c['properties'][key],(file,uid,key,saved)
                folder=out/'Additive' if summed else out
                with np.load(folder/f"{b['group']}-{uid}-8000.npz") as data:
                    for name,signal in [('N'+uid+'.LTZone.OutputPotential','filter_au'),('N'+uid+'.LTZone.Output','level'),
                                        (uid+'.GeneratorTrace','ref_filter_au'),(uid+'.Signal','ref_level')]:
                        x=load(d,name)[:4000]
                        assert np.array_equal(x[:,0],np.arange(4000)),(uid,name,x.shape)
                        error=np.max(abs(x[:,2]-data[signal]))
                        assert error<1e-12,(uid,cycle,name,error,x[0],data[signal][0])
                        rows.append([b['group'],uid,cycle,signal,len(x),error])
            print(b['group'],cycle,flush=True)
    table('Results/Pacemaker/Release','group cell cycle signal samples max_abs_difference',rows)

if __name__=='__main__':run(Path(sys.argv[1]).resolve())
