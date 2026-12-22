"""Run one stage 0 project on a Linux worker. Source XML and archived jobs are read only."""
import argparse
import json
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from packet_project_worker import run, sha, write, properties

C35 = [[20, i, j, 520] for i, j in (
    (117, 173), (119, 177), (118, 179), (119, 178), (119, 179),
    (118, 178), (118, 177), (117, 174))]
C31 = [[20, i, j, 520] for i, j in ((93, 389), (365, 405), (366, 406), (61, 164))]
CASES = {
    'C35-A': ('A-full-cold.json', C35),
    'C35-D': ('D-full-cold.json', C35),
    'C31-S': ('D-displaced-cold.json', C31),
    'C31-D': ('C31-D-full.json', C31),
    'C17R-D': ('D-tip-history.json', None),
    'C17R-A': ('A-joint-history.json', None),
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=CASES)
    parser.add_argument('node', type=int, choices=[4, 11, 17])
    parser.add_argument('executable', type=Path)
    parser.add_argument('expected_sha')
    parser.add_argument('dest', type=Path)
    parser.add_argument('--ini', type=Path)
    parser.add_argument('--templates', type=Path)
    parser.add_argument('--inputs', type=Path, help='Additional development check, independent of the original panel')
    args = parser.parse_args()
    base = Path('/media/user/Data' if args.node == 17 else '/home/user')/'Nmsdk-TimeLearner-Research'
    path, inputs = CASES[args.case]
    source = Path(path)
    original = json.loads(source.read_bytes())
    if original['train'] or not original['model'] or (inputs and original['target'] != inputs[0]):
        raise ValueError('wrong source job')
    if sha(args.executable) != args.expected_sha:
        raise ValueError('binary differs from declaration')
    if args.inputs:
        inputs = json.loads(args.inputs.read_bytes())
        if args.case.startswith('C17R-') and not isinstance(inputs,dict):
            raise ValueError('use explicit physical inputs for a modified history')
        if not inputs:
            raise ValueError('empty')
    job = dict(original, node=args.node, binary=args.expected_sha, limit=900)
    if inputs:
        job.update(inputs=inputs)
    out = args.dest.resolve()
    out.mkdir()
    runtime = out/'runtime'
    runtime.mkdir()
    exe = runtime/'NeuroModelerConsole'
    shutil.copy2(args.executable, exe)
    ini = args.ini or args.executable.with_suffix('.ini')
    shutil.copy2(ini, exe.with_suffix('.ini'))
    loader = []
    if args.node != 17:
        ld = runtime/'ld-linux-x86-64.so.2'
        shutil.copy2(base/'autonomous-59/runtime/Release'/ld.name, ld)
        loader = [ld, '--library-path', base/'d7-rx-01/lib']
    template = (args.templates or base/'project66-final/Packet25')/('C3-'+job['method'])
    task = out/'job.json'
    write(task, job)
    write(out/'source.json', dict(case=args.case, file=path, digest=sha(source),
          custom=sha(args.inputs) if args.inputs else None, ini=sha(ini),
          executable=str(args.executable), binary=sha(exe), loader=sha(loader[0]) if loader else None,
          template={p: sha(template/p) for p in ('Project.ini','Model_00.xml','Parameters_00.xml','Interface.xml')}))
    run(out/'project', template, task, exe, loader, args.node)
    state = properties(out/'project')
    usage = json.loads((out/'project/usage.json').read_bytes())
    print(args.case, args.node, usage['code'], usage['wall'], state.get('PacketPhase'),
          state.get('PacketError'), state.get('PacketResponses'), flush=True)
    if (usage['code'] != 0 or state.get('PacketPhase') != 'Done' or state.get('PacketError')
            or state['PacketModel'] != job['model'] or state['IsNeedToTrain'] != '0'):
        raise RuntimeError('project failed or changed model')


if __name__ == '__main__':
    main()
