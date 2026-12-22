"""Paired open checks of trained, confirmed and reloaded threshold policies."""
import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.areas import table
from TimeLearner.limits.labelled_reader import properties, verify, require, sha
from TimeLearner.limits.plain_project import assemble
from TimeLearner.limits.plain_trial import check_graph
from TimeLearner.limits.protocol import score, classify, YES, NO
from TimeLearner.limits.threshold_groups import propose
from TimeLearner.packet_project_reader import observation
from TimeLearner.common_temporal_comparison import physical_events
from tempfile import TemporaryDirectory


def read(path):
    return json.loads(path.read_bytes())


def inspect(directory, old, approximate=False):
    f = verify(directory, allow_approximate=approximate)
    source = verify(old)
    require(source['success'] != approximate and f['success'], 'incorrect experiment')
    p = properties(directory/'project')
    model = json.loads(p['PacketModel'])
    original = json.loads(properties(old/'project')['PacketEvidence'])
    require(model['request'] == original['request'] and f['target'] == source['target'] and
            f['observations'] == source['observations'], 'not the original measured structure or panel')
    if approximate:
        require(not model['separated'] and 'approximate_peaks' in model, 'strict outcome changed')
        try:
            verify(directory)
        except Exception as e:
            require('no strict admission' in str(e), 'unexpected rejection')
        else:
            raise ValueError('strict reader accepted approximate model')
    else:
        _, proposed = propose(old)
        require(f['threshold'] == proposed['theta'] and model['separated'], 'operating point')
    def physical_graph(folder):
        with TemporaryDirectory() as work:
            probe = Path(work)/'check'
            template = Path(__file__).resolve().parents[4]/'Bin/Configs/SpikeSamples/StructTrain/Packet25'/('C3-'+f['method'])
            assemble(folder/'project/network', f['target'], probe, template)
            return check_graph(probe, model, f['method'])
    graph = physical_graph(directory)
    flags = [score(row['label'], 520, spikes) for row,spikes in
             zip(f['observations'],model['confirmed_events'])]
    summary = dict(source=directory.name, node=f['node'], original=old.name, binary=f['binary'], model=f['model'],
                   graph=graph, signal=f['signal'], strict=int(not approximate), threshold=f['threshold'],
                   measured_gap=f['measurement']['high']-f['measurement']['low'],
                   train_calibration=f['windows']//3, positive=f['measurement']['positive'],
                   negative=f['measurement']['negative'],
                   positive_errors=sum(not x['correct'] and r['label']==YES for x,r in zip(flags,f['observations'])),
                   misses=sum(x['missed'] for x in flags), false=sum(x['false_response'] for x in flags),
                   repeated=sum(x['repeated'] for x in flags), early=sum(bool(x['early']) for x in flags),
                   late=sum(bool(x['late']) for x in flags), wall=f['wall'])
    cold = directory.with_name(directory.name+('-cold' if approximate else 'cold'))
    if directory.parent.parent.name != 'repeated4' and directory.name != 'G11':
        require(cold.is_dir(), 'missing reload')
    if cold.exists():
        job = read(cold/'job.json')
        require(not job['train'] and job['model']==p['PacketModel'] and job['binary']==f['binary'] and
                read(cold/'source.json')['trained_on']==sha(directory/'job.json') and
                read(cold/'project/usage.json')['pid']!=read(directory/'project/usage.json')['pid'] and
                graph==physical_graph(cold), 'new process did not restore this graph')
        rows, recovered, _, _ = observation(cold/'project',cold/'job.json')
        require(recovered==model and len(rows)==len(job['inputs']['windows']), 'cold model changed')
        events = []
        for t,r in zip(job['inputs']['windows'],rows):
            spikes = physical_events(r,t,model['threshold'])
            label = classify(f['target'],t,f['rule'])[1]
            events.append([t,label,spikes,score(label,520,spikes)['correct']])
        summary.update(cold=len(events), cold_events=json.dumps(events, separators=(',',':')))
    return summary


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('table', type=Path)
    p.add_argument('paths',nargs='+',type=Path)
    a = p.parse_args()
    rows = []
    for path in a.paths:
        name = path.name
        approximate = path.parent.name=='approx'
        if approximate:
            ref = Path('restrictions')/(name[:4]+('E' if name[3]=='A' else 'T')+'3-base')
        else:
            ref = Path('calibration/models')/(name[:3]+('A' if name[:3] in ('G04','G01') else 'D')+
                                              'T3-'+('fixed' if 'fixed' in name else 'base'))
        row = inspect(path,ref,approximate)
        print(path,row['threshold'],row['positive_errors'],row['false'],row.get('cold'),flush=True)
        rows.append(row)
    table(a.table, rows)
