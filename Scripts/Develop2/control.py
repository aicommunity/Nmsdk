"""Sequential controller tests. No production project is opened in place."""
from pathlib import Path
import csv
import psutil
import subprocess
import sys
import hashlib

sys.path.insert(0,str(Path(__file__).resolve().parents[1] / 'Education/Comparison'))
from console_single_thread import prepare, test
from run import execute

def run_control(exe, folder, worker):
    # The delayed callback intentionally produces one warning in worker mode.
    with (folder/'run.log').open('wb') as log, subprocess.Popen(
            [exe,'-c',folder/'project.ini'], cwd=exe.parent, stdout=log,
            stderr=subprocess.STDOUT, creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as proc:
        own = psutil.Process(proc.pid)
        started = own.create_time()
        try:
            code = proc.wait(timeout=45)
        except subprocess.TimeoutExpired:
            if (proc.poll() is None and own.pid == proc.pid and own.is_running()
                    and own.create_time() == started and Path(own.exe()).samefile(exe)):
                proc.terminate()
                proc.wait()
            raise
        assert code == 0, (folder,code)
    warnings = sum(p.read_bytes().count(b'waiting timed out')
                   for p in (folder/'EventsLog').glob('*.WARNING.*'))
    assert warnings == int(worker), (folder,warnings)

def main(work, ordinary, control):
    assert work.is_relative_to(Path('.lab').resolve()) and __debug__
    work.mkdir(parents=True)
    records = []
    for mode in [0,1]:
        for fractional in [False,True]:
            for repeat in range(1,4):
                name = f'control-{mode}-{int(fractional)}-{repeat}'
                folder = work / name
                prepare(folder, mode, 1, [16000,32000] if fractional else [2000,4000])
                if fractional:
                    ini = folder/'project.ini'
                    tag = b'<MaxCalculationModelTime>'
                    assert ini.read_bytes().count(tag) == 2
                    ini.write_bytes(ini.read_bytes().replace(tag,b'<FractionalModelTime>1</FractionalModelTime>'+tag))
                run_control(control, folder, mode)
                (control.parent / 'live.csv').rename(folder/'live.csv')
                with (folder/'live.csv').open() as f:
                    data = list(csv.DictReader(f))
                assert len(data) == (5 if not mode else 10 if fractional else 8)
                assert all(x['pass']=='1' and x['mode']==str(mode) for x in data)
                records.extend([name,x['case'],x['samples0'],x['samples1'],x['pass']] for x in data)
                print(name,len(data),flush=True)
    with (work/'control.csv').open('w',newline='') as f:
        csv.writer(f).writerows([['run','case','samples0','samples1','pass'],*records])
    ref = {}
    for mode in (0,1):
        for calc in (1,3):
            for hz in ([2000],[2000,4000]):
                result, rows = test(work/f'console-{mode}-{calc}-{len(hz)}', ordinary, mode, calc, hz, 30)
                assert result=='ok'
                for _,rate,signal,n,last,digest in rows:
                    assert n==rate//8 and abs(float(last)-(n-1)/rate)<1e-12
                    assert ref.setdefault((rate,signal),digest)==digest
    for save in [False,True]:
        folder = work / f'interval-{save}'
        prepare(folder, 0, 3, [2000])
        ini = folder/'project.ini'
        tag = b'<ProjectAutoSaveFlag>'
        interval = b'<ProjectAutoSaveModelTimeInterval>1</ProjectAutoSaveModelTimeInterval>'
        assert ini.read_bytes().count(tag)==1
        ini.write_bytes(ini.read_bytes().replace(tag,interval+tag))
        # End at exactly tick 2000. A longer run could legitimately save at
        # two different instants (the first interval and the final tick).
        execute(ordinary,folder,['-s','-t','0.9999','-x']+(['-S'] if save else []),folder/'console.log')
        assert interval in ini.read_bytes()
        messages = (folder/'console.log').read_bytes()
        assert b'auto-save failed' not in messages and b'save-project failed' not in messages
        # Release builds can omit qInfo. Read the actual saved project history.
        assert (folder/'History.xml').read_bytes().count(b'<save_point_') == 1
        print('interval',save,hashlib.sha256(ini.read_bytes()).hexdigest())

if __name__ == '__main__':
    main(*(Path(x).resolve() for x in sys.argv[1:]))
