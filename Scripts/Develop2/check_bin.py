"""Verify the release numeric and project records without saving the source XML."""
from pathlib import Path
import csv
from collections import defaultdict, Counter
import json
import subprocess
from lxml import etree

def main():
    changed = subprocess.check_output(['git', '-C', 'Bin', 'diff', '--name-only', '3faa126a55', '--',
                                      'Configs','Docs','ClDesc','HardwareCatalog','ArduinoFirmware'])
    assert not changed, changed[:512]
    with Path('Docs/Audit/Branch-History/Configuration-Decisions.csv').open(encoding='utf-8-sig') as f:
        data = list(csv.DictReader(f))
    assert Counter(r['action'] for r in data) == {'restore':21284,'review':486}
    grouping = defaultdict(list)
    for r in data:
        grouping[r['project']].append(r)
    count = 0
    restored = set()
    for path, group in grouping.items():
        doc = etree.fromstring((Path('Bin') / path).read_bytes(),etree.XMLParser(encoding='windows-1251'))
        for row in group:
            node, = doc.getroottree().xpath(row['xpath'])
            assert float(node.text.replace(',','.')) == float(row['repaired']), (row,node.text)
            count += 1
            if row['action']=='restore':
                restored.add(path)
    assert len(restored)==144
    print(len(restored),'restored files;',len(grouping),'files examined;',count,'values unchanged')
    for name in ('NNeuronLearner','NNeuronTrainer'):
        data = json.loads(Path(f'Bin/WatchPresets/PulseLibrary/{name}.json').read_bytes())
        assert data['className']==name
        preset, = [p for p in data['presets'] if p['id']=='first_input_and_response']
        assert [(s['path'],s['property']) for s in preset['series']]==[('Source1','Output'),('Neuron.LTZone','Output')]
    doc=etree.parse('Bin/WatchTemplates/2x1-overview.watch.xml')
    assert doc.findtext('GraphCount')=='2'
    assert all(doc.find('graph_'+str(i)) is not None for i in [0,1])
    print('2 presets, 1 layout OK')

if __name__ == '__main__':
    main()
