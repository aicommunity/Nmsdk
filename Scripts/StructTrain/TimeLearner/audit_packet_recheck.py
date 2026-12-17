"""Audit C8R. Only run full verification on the trusted reader while A is closed."""
from pathlib import Path
import json
import shutil
import tempfile

from . import common_temporal_comparison as cm
from .packet_project_worker import sha, properties
from .packet_project_reader import read, observation
from .packet_project_allocation import admit, score
from .packet_recheck import verify_declaration


def review(reader, tasks, *, private=False):
    decl = read(reader / 'declaration.json')
    cm.require(decl['name'] == 'C8R' and decl['known_target'], 'recheck')
    prior = decl['prior_commitment']
    info = read(reader / 'stability_prediction.json')
    for key in ('train', 'calibration'):
        cm.require(sha(reader / (key+'.json')) == prior[key], key)
    panel = [cm.packet(tuple(p['expected_source_ticks']))
             for p in read(reader / 'calibration.json')]
    target = list(panel[0].ticks)
    cm.require(len(panel) == 17 and target == read(reader / 'train.json')['expected_source_ticks'],
               'training panel')
    for m in 'DA':
        task = tasks / (m+'-train.json')
        job = read(task)
        project = tasks / (m+'-train')
        run = read(project / 'usage.json')
        cm.require(run['task'] == sha(task) and run['code'] == 0 and
                   run['node'] == job['node'] == decl['train_host'] and
                   run['start'] >= decl['time'] and run['binary'] == job['binary'] == decl['binary']
                   and run['parameters'] == sha(project/'Parameters_00.xml') and
                   run['initial'] == sha(project/'initial.json'), 'training process')
        cm.require(job['method'] == m and job['target'] == target and job['robust'] and
                   job['calibration'] == [list(p.ticks) for p in panel[1:]]
                   and job['train'] and not job['model'] and not job['inputs'], 'training inputs')
        initial, after = read(project/'initial.json'), properties(project)
        cm.require(initial['IsNeedToTrain'] == '1' and after['IsNeedToTrain'] == '0',
                   'training request')
        for p in (initial, after):
            cm.require(p['PacketRobustness'] == p['PacketMode'] == '1' and
                       json.loads(p['PacketInputs']) == [] and json.loads(p['PacketTarget']) == target
                       and json.loads(p['PacketCalibration']) == job['calibration'], 'settings')
    cm.require(not list(reader.glob('A-admission*')) and not list(reader.glob('A-result*'))
               and not list(tasks.glob('A-part*')) and not list(tasks.glob('A-cold*')),
               'unexpected release')
    a = properties(tasks / 'A-train')
    cm.require(a['component'] == 'NNeuronAxoneTimeLearner' and a['PacketPhase'] == 'Failed'
               and a['PacketError'] == info['A']['error'] and a['PacketWindows'] == '0'
               and not a['PacketModel'] and not read(tasks/'A-train/initial.json')['PacketModel'],
               'axon refusal')
    rows, model, source, graph = observation(tasks/'D-train', tasks/'D-train.json')
    saved = read(reader/'D-admission.json')
    level = model['threshold']
    detail = [cm.measure(row, panel[i%17], graph if i>=17 else source,
                         level if i>=17 else .99) for i,row in enumerate(rows)]
    low = max([detail[0]['before'],model['stability']['low']] +
              [max(r['before'],r['after']) for r in detail[1:17]])
    high = detail[0]['after']
    cm.require(detail == saved['details'] and detail[17:34] == detail[34:]
               and low < level < high and (low+high)/2 == level
               and not any(r['spikes'] for r in detail[:17]+detail[18:34])
               and detail[17]['spikes'] == [model['confirmed_tick']] and
               saved['proof']['graph'] == graph and saved['sha'] == cm.digest(saved['proof'])
               and json.loads(saved['model']) == model, 'training disagreement')
    report = dict(design=prior['design'], A=dict(reason=a['PacketError'], admitted=False,
                  false_positives=None), D=dict(graph=graph, threshold=level, high=high, low=low,
                  calibration_tick=model['confirmed_tick'], admitted=True))
    if not private:
        return report
    verify_declaration(reader)
    with tempfile.TemporaryDirectory() as folder:
        tmp = Path(folder)
        (tmp/'sealed').symlink_to((reader/'sealed').resolve(), target_is_directory=True)
        for f in ('declaration.json','stability_prediction.json'):
            shutil.copyfile(reader/f,tmp/f)
        admit(tmp,tasks,'D')
        check = read(tmp/'D-admission.json')
        check['released'] = saved['released']
        cm.require(check == saved, 'reader admission')
        for part in ('part0','part1','part2','cold'):
            name = 'D-'+part
            task = read(tasks/(name+'.json'))
            usage = read(tasks/name/'usage.json')
            cm.require(task['binary'] == decl['binary'] and usage['start'] >= saved['released']-10
                       and task['method']=='D' and task['phase']==part and not task['train']
                       and task['target']==target and task['robust'], 'recognition process')
        result = score(tmp,tasks,'D')
        cm.require(result == read(reader/'D-result.json') and result['complete'], 'recognition')
        inputs = [p for i in range(3) for p in read(tasks/f'D-part{i}.json')['inputs']]
        worst = max(max(row['before'],row['after']) for ticks,row in zip(inputs,result['observed'])
                    if ticks != target)
        report['recognition'] = dict(target=result['target'], groups=result['by_group'],
                                     false_positives=result['false_positives'], count=result['negatives'],
                                     cold_equal=result['cold_equal'], largest_negative_peak=worst,
                                     result_sha256=sha(reader/'D-result.json'))
    return report


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path)
    parser.add_argument('--private', action='store_true', help='requires original seal and held-out traces')
    args = parser.parse_args()
    folder = args.folder
    for name,value in read(folder/'manifest.json').items():
        cm.require(sha(folder/name) == value, 'manifest '+name)
    current = review(folder/'reader', folder/'projects', private=args.private)
    archive = read(folder/'audit.json')
    if not args.private:
        del archive['recognition']
    cm.require(current == archive, 'audit mismatch')
    print(json.dumps(current, indent=2))
