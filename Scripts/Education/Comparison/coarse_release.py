"""Validate the release build on a fresh IaFMidpoint project against the research run."""
from coarse_gui import inspect,samples,execute,Path,shutil,digest,out,table,prefix,np,sys
import json

if __name__=='__main__':
    if len(sys.argv)==5:prefix=sys.argv[4]
    base=Path(sys.argv[1]).resolve()
    base.mkdir()
    for k in ('ClDesc','RTlibs','Styles','Platform/Win'):
     shutil.copytree(Path(sys.argv[2])/k,base/'Bin'/k,ignore=shutil.ignore_patterns('*.exe','*.projecthist','EventsLog','*.log','*.dmp'))
    results=[]
    for name in ['NeuroModeler','NeuroModelerConsole']:
     app=base/'Bin/Platform/Win'/(name+'.exe')
     shutil.copyfile(Path('.lab/b/runtime/Release')/app.name,app)
     results.append([app.name,digest(app)])
    cfg=json.loads((out.parents[1]/'Experiments/IaFMidpoint.json').read_text())
    d=base/'project'
    shutil.copytree(samples/'ModelComparison'/cfg['gui']['name'],d)
    inspect(d)
    execute(app,d,['-s','-t',str(cfg['gui']['stop_s']),'-S','-x'],d/'run.log')
    inspect(d)
    assert b'name not found:' not in (d/'run.log').read_bytes()
    table(prefix+'Release','file sha256',results)
    a=[]
    for p in d.rglob('*.txt'):
     r=np.loadtxt(p)
     t=np.loadtxt(Path(sys.argv[3])/'capture0/StatisticLog'/p.name)
     assert len(r)==round(cfg["gui"]["frequency_hz"]*cfg["gui"]["stop_s"]) and r.shape==t.shape
     delta=np.max(abs(t[:,2:]-r[:,2:]))
     print(p.name,delta)
     assert delta<1e-10
     a.append([p.name,len(r),delta,digest(p)])
    assert len(a)==4
    table(prefix+'Release-Signals','signal samples max_difference sha256',sorted(a))
