"""Replay old projects against the immutable pre-extension 8 kHz series."""
from campaign import groups,Path,samples,execute,exe,np,sys,load,root,table
import shutil

def replay(dest):
    rows=[]
    for group,cs in groups.items():
        d=dest/group
        d.mkdir(exist_ok=False,parents=True)
        for f in ['project.ini','Model_00.xml','Parameters_00.xml','Interface.xml']:
            shutil.copyfile(samples/'Article2022'/group/f,d/f)
        execute(exe,d,['-s','-t','0.4' if group=='Fig5' else '0.2','-x'],d/'run.log')
        for c in cs:
            old=np.loadtxt(root/f'Results/Traces/{group}-{c[0]}-8000.csv.gz',skiprows=1,delimiter=',')
            x=load(d,c[0]+'.Output')
            assert np.array_equal(x[:,0],np.arange(len(old)))
            assert np.array_equal(x[:,1:],old[:,[0,5,6,7]]),(group,c[0])
            rows.append([group,c[0],len(old),'identical'])
        print(group,flush=True)
    table('Results/Legacy-Networks/Original2022','group case samples time_potential_events_offset',rows)
if __name__=='__main__':replay(Path(sys.argv[1]).resolve())
