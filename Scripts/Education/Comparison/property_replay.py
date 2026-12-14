"""Replay all 29 GUI projects in a normal console against archived Release traces."""
from collections import defaultdict
from pathlib import Path
import hashlib
import shutil
import sys
import numpy as np
from native import xml, read, save, execute
from verified_map import docs, samples, rows, require
from parallel_parents import write


def prepare(project, controls, folder):
    shutil.copytree(samples/project, folder)
    if project.startswith('Article2022/'):
        return
    for name in ('Model_00.xml', 'Parameters_00.xml'):
        tree = read(folder/name)
        components = tree.find('Model/Components')
        if components.find('Recorder') is not None:
            components.remove(components.find('Recorder'))
        components.append(read(samples/'Article2022/Fig5'/name).find('Model/Components/Recorder'))
        components.set('Size', str(len(components)))
        if name == 'Model_00.xml':
            links = tree.find('Model/Links')
            for control in controls:
                src, port = Path(control['signal']).stem.rsplit('.', 1)
                edge = next((e for e in links if e.findtext('Item') == src
                             and e.find('Item').get('Name') == port), None)
                if edge is None:
                    edge = xml.SubElement(links, 'elem', Type='ULink')
                    xml.SubElement(edge, 'Item', Type='ULinkSide', Name=port, Index='-1').text=src
                for connector in edge.findall('Connector'):
                    if connector.text == 'Recorder':
                        edge.remove(connector)
                xml.SubElement(edge, 'Connector', Type='ULinkSide', Name='InputMatrixData', Index='-1').text='Recorder'
            links.set('Size', str(len(links)))
        save(folder/name, tree)


def run(exe, base, report='Editor-Replay'):
    require(not base.exists(), base)
    binary = hashlib.sha256(exe.read_bytes()).hexdigest()
    controls = defaultdict(list)
    for r in rows('Reference-Neuron/Recovery.csv'):
        controls[r['project']].append(r)
    results = []
    for project, group in sorted(controls.items()):
        duration, = {r['duration_s'] for r in group}
        folder = base/project
        prepare(project, group, folder)
        execute(exe, folder, ['-s', '-t', duration, '-x'], folder/'run.log')
        files = {f.relative_to(folder).as_posix() for f in (folder/'StatisticLog').glob('*.txt')}
        require(files == {r['signal'] for r in group}, (project, files))
        with np.load(docs/'Reference-Neuron/Signals'/(folder.name+'.npz'), allow_pickle=False) as archive:
            for r in group:
                data = np.loadtxt(folder/r['signal'], ndmin=2)
                reference = np.column_stack([archive['tick_clock'], archive[Path(r['signal']).stem]])
                digest = hashlib.sha256(data.tobytes()).hexdigest()
                require(data.shape == (int(r['samples']), int(r['columns'])), r['signal'])
                require(digest == r['shared_sha256'] and np.array_equal(data,reference), (project,r['signal']))
                results.append([project,r['signal'],*data.shape,digest,binary])
        print(project, len(group), flush=True)
    require(len(controls)==29 and len(results)==155 and sum(r[2] for r in results)==1615534, 'coverage')
    require(binary == hashlib.sha256(exe.read_bytes()).hexdigest(), exe)
    write(report, 'project signal samples columns shared_sha256 console_sha256', results)


if __name__ == '__main__':
    run(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
