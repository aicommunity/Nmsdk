"""Run two-channel controller checks, one isolated process per repetition."""
from console_single_thread import prepare,Path,shutil,csv,subprocess,psutil,sys,hashlib
import os

def run(base,exe,baseline=False,fractional=False):
    audit=Path('Docs/Audit/Branch-History')
    base.mkdir(parents=True)
    dst=base/'Bin/Platform/Win'
    src=Path('.lab/production/Bin/Platform/Win')
    shutil.copytree(src,dst,ignore=shutil.ignore_patterns('*.exe','*.pdb','EventsLog','*.log','*.dmp','live.csv'))
    shutil.copyfile(exe,dst/'LiveControl.exe')
    for folder in ('ClDesc','Styles','RTlibs'):
        shutil.copytree(src.parents[1]/folder,base/'Bin'/folder)
    rows=[]
    for mode in [0,1]:
        for repeat in range(1,4):
            project=base/f'project-{mode}-{repeat}'
            prepare(project,mode,1,[16000,32000] if fractional else [2000,4000])
            if fractional:
                ini=project/'project.ini'
                raw=ini.read_bytes()
                tag=b'<MaxCalculationModelTime>'
                assert raw.count(tag)==2
                ini.write_bytes(raw.replace(tag,b'<FractionalModelTime>1</FractionalModelTime>'+tag))
            log=project/'console.log'
            with log.open('wb') as stream,subprocess.Popen([dst/'LiveControl.exe','-c',project/'project.ini'],
                    cwd=dst,stdout=stream,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW) as p:
                own=psutil.Process(p.pid)
                stamp=own.create_time()
                try:code=p.wait(timeout=45)
                except subprocess.TimeoutExpired:
                    if (p.poll() is None and own.pid==p.pid and own.is_running() and own.create_time()==stamp
                        and Path(own.exe()).samefile(dst/'LiveControl.exe')):
                        p.terminate()
                        p.wait()
                    raise
            print(mode,repeat,code,flush=True)
            assert code==(21 if baseline and mode else 0),log
            with (dst/'live.csv').open() as f:
                results=list(csv.DictReader(f))
            assert len(results)==(5 if mode==0 else (10 if fractional else 8))
            assert [r['case'] for r in results]==(['single_step']*3+['both_finished','reset_one_step']
                if not mode else ['one_finished','user_pause','resume']+(['fractional_pause','fractional_resume'] if fractional else [])+['reset_restart','pause_before_step','manual_after_pause','pause_all','delayed_callback'])
            for r in results:
                assert r['mode']==str(mode)
                if baseline and r['case'] in ('pause_before_step','manual_after_pause'):
                    if r['case']=='pause_before_step':assert r['pass']=='0' and r['samples0']=='1'
                elif not baseline or r['case']!='pause_all':assert r['pass']=='1'
                assert int(r['timeouts1'])==0 and int(r['timeouts0'])==int(r['case']=='delayed_callback')
                rows.append([repeat,*r.values()])
            (dst/'live.csv').rename(project/'live.csv')
    with (audit/('Live-Clock.csv' if fractional else 'Live-Before.csv' if baseline else 'Live-Control.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([['run',*results[0].keys()],*rows])

def mirror(base,corrected):
    message=b'UEngineControl::PauseChannel - Calculation complete waiting timed out. Channel: 0'
    def hits(folder,kind):
        return sum(line.count(message) for path in folder.glob('*.log.'+kind+'.*')
                   for line in path.read_bytes().splitlines())
    system=base/'Bin/Platform/Win/EventsLog'
    assert hits(system,'WARNING')==3 and hits(system,'FATAL')==0
    rows=[]
    for mode in [0,1]:
        for repeat in range(1,4):
            project=base/f'project-{mode}-{repeat}'
            with (project/'live.csv').open() as f:
                results=list(csv.DictReader(f))
            assert all(r['pass']=='1' for r in results)
            events=project/'EventsLog'
            warn=hits(events,'WARNING')
            fatal=hits(events,'FATAL')
            assert (warn,fatal)==((mode,0) if corrected else (0,mode))
            rows.append(['selected' if corrected else 'before',mode,repeat,len(results),warn,fatal])
    return rows

def compare(before,selected):
    rows=mirror(before,False)+mirror(selected,True)
    with Path('Docs/Audit/Branch-History/Live-Mirror.csv').open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator='\n').writerows([['version','mode','run','checks','project_warning','project_fatal'],*rows])

if __name__=='__main__':
    if sys.argv[3:]==['--fractional']:
        base=Path(sys.argv[1]).resolve()
        run(base,Path(sys.argv[2]).resolve(),fractional=True)
        mirror(base,True)
        sys.exit(0)
    run(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
    if len(sys.argv)>3:compare(Path(sys.argv[3]),Path(sys.argv[1]))
