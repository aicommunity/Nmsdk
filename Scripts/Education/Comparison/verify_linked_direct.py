"""Verify direct links and clocks in the console work folders of linked_direct.py."""
import json
from pathlib import Path
import sys
import numpy as np
from linked_direct import folder, base, check, table, read, inertia
from matlab_results import digest


def verify_model(tree, batch):
    comp = tree.find('Model/Components')
    check(not any(x.get('Class') == 'NFileGenerator' for x in comp.iter()), 'unexpected file input')
    incoming = {}
    for link in tree.find('Model/Links'):
        item = link.find('Item')
        for sink in link.findall('Connector'):
            incoming.setdefault((sink.text, sink.get('Name')), []).append((item.text, item.get('Name')))
    names = []
    for case in batch['cases']:
        uid = case['id']
        check(comp.find(uid).get('Class') == 'NArticleNeuron', uid)
        check(comp.find('N'+uid).get('Class') == 'NSPNeuronBio', uid)
        check(incoming[uid, 'Input'] == [('Mux'+uid, 'OutputMatrixData')], uid)
        check(list(map(int, comp.findtext(uid+'/Parameters/SynapseSites').split())) == case['sites'], uid)
        expected = []
        for site, src in zip(case['sites'], case['sources'], strict=True):
            part = 'Dendrite1_'+str(4-abs(site)) if abs(site)<4 else 'Soma1'
            synapse = 'N'+uid+'.'+part+('.InhSynapse1' if site<0 else '.ExcSynapse1')
            stim = src == 'PGenerator'
            native = src if stim else 'N'+src+'.LTZone'
            check(incoming[synapse, 'Input'] == [(native, 'Output')], synapse)
            signal = (src, 'Output' if stim else 'Signal')
            if site < 0:
                check(incoming['Copy'+uid, 'InputMatrixData'] == [signal], uid)
                signal = ('Copy'+uid, 'OutputMatrixData')
            expected.append(signal)
            names.append((src, uid, site, synapse))
        check(incoming['Mux'+uid, 'InputMatrixData'] == expected, uid)
    return names


def verify(work):
    clocks, topology = [], []
    for protocol in sorted(folder.glob('*/Protocol.json')):
        dest = protocol.parent
        batch, = json.loads(protocol.read_text())['batches']
        pair = batch['group']
        hz, = batch['hz']
        log = read(base + dest.name + '/Repeat')
        for trial in [1, 2]:
            d = work / pair / f'{hz}-{trial}'
            info = json.loads((d/'done.json').read_text())
            check(info['batch'] == batch, d)
            tree = inertia.read(d/'Model_00.xml')
            paths = verify_model(tree, batch)
            if trial == 1:
                topology.extend([[pair, hz, *path] for path in paths])
            ini = (d/'project.ini').read_bytes()
            check(b'<FractionalModelTime>1</FractionalModelTime>' in ini, d)
            data = np.loadtxt(d/'trace.tsv', skiprows=1, usecols=(0, 1, 2))
            check(len(data) == hz and np.array_equal(data[:,0], np.arange(hz)), d)
            error = np.max(abs(data[:,1]-(data[:,0]+1)/hz))
            check(error < 1e-9, d)
            active = np.flatnonzero(data[:,2])
            check(np.array_equal(active, np.arange(round(.15*hz), round(.151*hz)))
                  and np.all(data[active,2] == 1), d)
            for cell in batch['cases']:
                uid = cell['id']
                row, = [x for x in log if x['trial']==str(trial) and x['cell']==uid]
                check(info['sha256']==row['console_sha256'] and info[uid]==row['numeric_sha256'], d)
            clocks.append([pair, hz, trial, error, active[0], len(active), digest(d/'Model_00.xml'),
                           digest(d/'Parameters_00.xml'), digest(d/'project.ini')])
        check(clocks[-1][3:] == clocks[-2][3:], pair)
    table(base+'Clocks','pair Hz trial clock_error_s first_tick active_ticks model_sha256 parameters_sha256 ini_sha256',clocks)
    table(base+'Links','pair Hz source target site native_synapse',topology)


if __name__ == '__main__':
    verify(Path(sys.argv[1]))
