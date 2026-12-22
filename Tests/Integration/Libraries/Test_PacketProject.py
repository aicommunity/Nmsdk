"""Linux opt-in regression. Run one stock C3 project twice and reject a foreign model."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile


def require(ok, message):
    if not ok:
        raise RuntimeError(message)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source', type=Path)
    parser.add_argument('binary', type=Path)
    parser.add_argument('method', choices=['A','D'])
    parser.add_argument('--loader', nargs=2, metavar=('LOADER','LIBRARY_PATH'))
    a = parser.parse_args()
    root = a.source.resolve()
    sys.path.insert(0, str(root/'Scripts/StructTrain'))
    from TimeLearner.packet_project_worker import run, properties, sha, write
    from TimeLearner.packet_project_reader import observation

    data = root/'Tests/Integration/Libraries/data/C35.json'
    fixture = json.loads(data.read_bytes())
    template = root/'Bin/Configs/SpikeSamples/StructTrain/Packet25'/('C3-'+a.method)
    with tempfile.TemporaryDirectory(prefix='packet-') as name:
        work = Path(name)
        exe = work/'NeuroModelerConsole'
        shutil.copy2(a.binary,exe)
        shutil.copy2(a.binary.with_suffix('.ini'),exe.with_suffix('.ini'))
        loader = [a.loader[0],'--library-path',a.loader[1]] if a.loader else []
        # The second window is a known false detection for A on the exact task.
        windows = [[20,117,173,520],[20,119,177,520],[20,118,177,520]]
        expected = [[632],[632],[]] if a.method=='A' else [[544],[],[]]
        job = dict(fixture[a.method], binary=sha(exe), train=False, limit=900,
                   node=0, inputs={'version':2,'windows':windows})
        task = work/'cold.json'
        write(task,job)
        project = work/'cold'
        run(project, template, task, exe, loader, 0)
        rows, _, _, _ = observation(project,task)
        require(len(rows)==3, 'missing cold records')
        state = properties(project)
        require(json.loads(state['PacketResponses'])==expected, 'wrong responses')
        raw, = (project/'raw').glob('*.raw')
        # Open the exact saved Project.ini/Model/Parameters. No re-export or XML edits.
        subprocess.run([*loader, exe, '--config', project/'Project.ini', '--start-calc',
                        '--calc-time', '4.56', '--save-project', '--exit-after-calc'],
                       cwd=project, check=True, timeout=900)
        again = properties(project)
        for key in ('PacketModel','PacketInputs','PacketPhase','PacketError','PacketWindows',
                    'PacketResponses','PacketSpikes','IsNeedToTrain'):
            require(state[key]==again[key], 'reopen changed '+key)
        replay, = set((project/'raw').glob('*.raw'))-{raw}
        require(sha(raw)==sha(replay), 'raw trace changed on reopen')
        print(a.method, expected, 'identical after reopen',sha(raw),flush=True)

        # A correctly signed model from the other component must fail binding before any events.
        other = 'D' if a.method=='A' else 'A'
        foreign = work/'foreign.json'
        write(foreign,dict(job,model=fixture[other]['model'],inputs=[windows[0]]))
        bad = work/'foreign'
        run(bad,template,foreign,exe,loader,0)
        state = properties(bad)
        require(json.loads((bad/'usage.json').read_bytes())['code']==0
                and state['PacketPhase']=='Failed' and state['PacketError']=='packet_model_mismatch'
                and int(state['PacketWindows'])==0 and not list((bad/'raw').glob('*.raw')),
                'foreign model did not fail cleanly')
        print(a.method, 'rejected foreign model')


if __name__ == '__main__':
    main()
