"""Audit only versioned configurations, independent of user copies and generated logs."""
from collections import Counter
import csv
from pathlib import Path
import re
import subprocess

root = Path(__file__).resolve().parents[2]
bin_dir = root / 'Bin'
out = root / 'Docs/GUI/ExperimentCatalog'
families = {'StructuralTraining', 'StructTrainClassic', 'StructTrainAutoPreset',
            'SpikeSamples/StructTrain', 'SpikeSamples/Classifier'}


def inventory():
    names = subprocess.check_output(['git', 'ls-files', '-z', ':(icase)*project.ini'], cwd=bin_dir)
    for name in names.decode('utf-8').split('\0'):
        if not name.startswith('Configs/'):
            continue
        parts = name.split('/')
        family = '/'.join(parts[1:3]) if parts[1] == 'SpikeSamples' else parts[1]
        if family not in families:
            continue
        directory = (bin_dir / name).parent
        files = {f.name.lower(): f for f in directory.iterdir() if f.is_file()}
        xml = files['model_00.xml'].read_bytes() if 'model_00.xml' in files else b''
        classes = sorted(set(re.findall(rb'Class="(N[^"]{0,55}(?:Learner|Trainer|Classifier)[^"]{0,12})"', xml)))
        group = 'candidate'
        if b'NNeuronTimeLearner' in classes:
            group = 'time-learner'
        elif '/DiscrepancyDiagnosis/' in name or '/LegacyInference/' in name:
            group = 'diagnosis' if '/DiscrepancyDiagnosis/' in name else 'inference'
        elif family == 'StructuralTraining':
            group = 'templates'
        elif not classes:
            group = 'manual-review'
        yield [family, name[8:], group, ' '.join(x.decode() for x in classes),
               int('patterns.json' in files), int('readme.md' in files)]


if __name__ == '__main__':
    rows = list(inventory())
    print(Counter(r[0] for r in rows), Counter(r[2] for r in rows))
    with (out / 'Inventory.csv').open('w', encoding='utf-8-sig', newline='') as stream:
        writer = csv.writer(stream, lineterminator='\n')
        writer.writerow(['family', 'configuration', 'scope', 'classes', 'patterns', 'readme'])
        writer.writerows(rows)
