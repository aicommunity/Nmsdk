"""Repeat open L09 cases with another executable. Never modify a frozen assignment."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits import series_fit
from TimeLearner.limits.independent import read, write, sha, expected, require
from TimeLearner.limits.labelled_reader import verify
from TimeLearner.packet_project_worker import properties


def observe(folder, spec, arm, node, binary):
    project = folder / 'project'
    job = folder / 'job.json'
    require(read(job) == dict(expected(spec, arm), node=node, binary=binary), 'changed training panel')
    use = read(project / 'usage.json')
    require(use['task'] == sha(job) and use['code'] == 0 and use['binary'] == binary
            and use['node'] == node and use['initial'] == sha(project / 'initial.json')
            and use['parameters'] == sha(project / 'Parameters_00.xml'), 'incomplete project')
    initial = read(project / 'initial.json')
    after = properties(project)
    require(initial['IsNeedToTrain'] == '1' and after['IsNeedToTrain'] == '0', 'training switch')
    data = dict(name=spec['name'] + arm, binary=binary, node=node, cpu=use['cpu'],
                job=sha(job), parameters=use['parameters'], wall=use['wall'])
    if after['PacketError'] in ('packet_first_contact_unavailable', 'packet_first_contact_geometry'):
        require(arm in ('DT2', 'DE2') and after['PacketPhase'] == 'Failed'
                and after['PacketWindows'] == '0' and not use['raw']
                and not after['PacketEvidence'] and not after['PacketModel'], 'invalid refusal')
        return dict(**data, state=after['PacketError'], windows=0)
    fit = verify(folder)
    require(fit['target'] == spec['target'] and fit['binary'] == binary, 'assignment')
    network = {}
    if fit['success']:
        for filename in ('connections.json', 'Model_00.xml', 'Parameters_00.xml'):
            network[filename] = sha(project / 'network' / filename)
    return dict(**data, state='model' if fit['success'] else 'gap', signal=fit['signal'],
                windows=fit['windows'], graph=network, threshold=fit['threshold'], model=fit['model'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases', type=Path)
    parser.add_argument('node', type=int, choices=(4, 11, 12, 17))
    parser.add_argument('executable', type=Path)
    parser.add_argument('binary')
    parser.add_argument('jobs', type=int)
    parser.add_argument('names', nargs='+')
    parser.add_argument('--run', action='store_true', help='Launch a fresh run in an empty directory')
    parser.add_argument('--changed', action='store_true', help='Report differences for a modified algorithm')
    args = parser.parse_args()
    require(len(set(args.names)) == len(args.names), 'duplicate case')
    cases = read(args.cases)
    exe = args.executable.resolve()
    if args.run:
        require(sha(exe) == args.binary, 'wrong binary')
        require(not any(Path(name).exists() for name in args.names), 'existing case')

    def check(name):
        spec, arm, original = cases[name]
        require(name == original['name'] == spec['name'] + arm and Path(name).name == name, 'case')
        folder = Path(name)
        if args.run:
            command = series_fit.command(spec, arm, exe, folder)
            command[2] = str(args.node)
            command[4] = args.binary
            with open(name + '.log', 'xb') as log:
                subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
        result = observe(folder, spec, arm, args.node, args.binary)
        fields = ('state', 'windows', 'signal', 'model', 'graph', 'threshold')
        result['differences'] = [k for k in fields if original.get(k) != result.get(k)]
        report = Path(name + '.repeat.json')
        if args.run:
            write(report, result)
        require(read(report) == result, 'repeat record')
        print(name, result['state'], result['windows'], result['differences'], flush=True)
        return not result['differences']

    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results = list(pool.map(check, args.names))
    require(args.changed or all(results), 'unexpected difference from L09')


if __name__ == '__main__':
    main()
