"""Audit an early refusal of both Packet25 learners without the sealed test."""
from pathlib import Path
import json
from .common_temporal_comparison import digest, require
from .packet_project_worker import properties, sha


def verify_refusals(root):
    reader, tasks = root / 'reader', root / 'projects'

    def read(path):
        return json.loads(path.read_bytes())

    require(not list(root.rglob('*.closed')) and not list(root.rglob('allocation.json')),
            'private allocation in public archive')
    commitment = read(reader / 'commitment.json')
    declaration = read(reader / 'declaration.json')
    require(digest(declaration) == commitment['declaration'] and declaration['robust'],
            'protocol')
    for key in ('train', 'calibration'):
        require(sha(reader / (key+'.json')) == commitment[key], key)
    target = read(reader / 'train.json')['expected_source_ticks']
    samples = [p['expected_source_ticks'] for p in read(reader / 'calibration.json')]
    require(samples[0] == target and len(samples) == 17, 'calibration panel')
    forecast = read(reader / 'stability_prediction.json')
    require({p.name for p in tasks.iterdir()} ==
            {m+'-train'+ext for m in 'DA' for ext in ('', '.json')}, 'extra tasks')
    require(not any(reader.glob('*-admission.json')) and not any(reader.glob('*-result.json')),
            'unexpected admission')
    result = {}
    for method, component in [('D', 'NNeuronTimeLearnerBranch'), ('A', 'NNeuronAxoneTimeLearner')]:
        project = tasks / (method+'-train')
        taskfile = project.with_suffix('.json')
        job, run = read(taskfile), read(project / 'usage.json')
        require(job['method'] == method and job['robust'] and job['train'] and
                job['phase'] == 'train' and job['model'] == '' and job['inputs'] == [] and
                job['target'] == target and job['calibration'] == samples[1:], 'task')
        require(run['code'] == 0 and run['raw'] == [] and
                run['binary'] == job['binary'] == declaration['binary'] and
                run['node'] == job['node'] == declaration['train_host'] and
                declaration['time'] <= run['start'] and run['task'] == sha(taskfile) and
                run['initial'] == sha(project / 'initial.json') and
                run['parameters'] == sha(project / 'Parameters_00.xml'), 'run')
        before, after = read(project / 'initial.json'), properties(project)
        for p in (before, after):
            require(p['component'] == component and p['PacketMode'] == p['PacketRobustness'] == '1'
                    and p['PacketModel'] == '' and json.loads(p['PacketInputs']) == []
                    and json.loads(p['PacketCalibration']) == samples[1:]
                    and json.loads(p['PacketTarget']) == target, 'project')
        error = forecast[method]['error']
        require(before['IsNeedToTrain'] == '1' and after['IsNeedToTrain'] == '0' and
                after['PacketPhase'] == 'Failed' and error and error == after['PacketError']
                and after['PacketWindows'] == '0' and not after['PacketResponses'], 'refusal')
        result[method] = dict(error=error, trained=False, calibrated=False, admitted=False,
                              windows=0, false_positives=None, target_response=None)
    return dict(target=target, design=commitment['design'], methods=result)


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archive', type=Path)
    folder = parser.parse_args().archive
    for name, value in json.loads((folder/'manifest.json').read_bytes()).items():
        require(sha(folder/name) == value, 'manifest mismatch: '+name)
    report = verify_refusals(folder)
    require(report == json.loads((folder/'audit.json').read_bytes()), 'audit mismatch')
    print(json.dumps(report, indent=2))
