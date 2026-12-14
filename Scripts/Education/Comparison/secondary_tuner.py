from pathlib import Path
import shutil,re,subprocess as sp,sys,hashlib
from parallel_parents import write
from native import read

def run(work):
    base=Path('.lab/limit-release1/Bin')
    work=work.resolve()
    work.mkdir(parents=True)
    root=work/'Bin'
    for name in ['RTlibs','Platform/Win']:
        shutil.copytree(base/name,root/name,ignore=shutil.ignore_patterns('*.exe','*.log','EventsLog'))
    for name in ['ClDesc','WatchPresets']:
        if (Path('Bin')/name).is_dir():shutil.copytree(Path('Bin')/name,root/name)
    cwd=root/'Platform/Win'
    ini=cwd/'NeuroModelerConsole.ini'
    ini.write_bytes(ini.read_bytes().replace(Path('Bin').resolve().as_posix().encode(),root.as_posix().encode()))
    app=cwd/'PulseLibIntervalTuner.exe'
    shutil.copyfile(Path('.lab/b/runtime/Release')/app.name,app)
    sample=Path('Configs/Bakhshiev/TestTrain/Parameters_00.xml')
    file=root/sample
    file.parent.mkdir(parents=True)
    original=(Path('Bin')/sample).read_bytes()
    def values():
        tree=read(file)
        return [[float(v) for v in tree.find('Model/Components/'+key+'/Parameters/InputPattern').text.split()]
                for key in ('NeuronLearner','NeuronTrainer')]
    results=[]
    for trial in [1,2]:
        file.write_bytes(original)
        before=values()
        p=sp.run([str(app)],cwd=cwd,stdout=sp.PIPE,stderr=sp.STDOUT,creationflags=sp.CREATE_NO_WINDOW)
        (work/f'run{trial}.log').write_bytes(p.stdout)
        print(p.returncode,p.stdout[-220:])
        assert p.returncode==0
        scale=float(re.search(rb'Best combination: tscale=([\d.]+)',p.stdout)[1])
        scores=re.findall(rb'totalScore=(\S+)',p.stdout)
        assert len(scores)==54 and set(scores)=={b'0'}
        assert scale==1 and file.read_bytes()==original
        after=values()
        assert [len(row) for row in after]==[4,5]
        assert after==[[v*scale for v in row] for row in before]
        assert original==(Path('Bin')/sample).read_bytes()
        results.append([trial,hashlib.sha256(app.read_bytes()).hexdigest(),len(scores),scale,*[str(x) for x in after],
                        hashlib.sha256(file.read_bytes()).hexdigest()])
    assert results[0][1:]==results[1][1:]
    write('Secondary-Interval-Run','trial executable_sha256 combinations scale learner trainer output_sha256',results)

if __name__=='__main__':run(Path(sys.argv[1]))
