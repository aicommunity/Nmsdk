"""Verify the 14 complete Iris records without consulting the generated catalogue."""
from hashlib import sha256
import json
from pathlib import Path
import re


EXPERIMENT = Path('Эксперименты/Исследование/0 на 1+4 для 150 примеров')
ARCHIVE = Path('App/ResearchPortal/data/Iris2022.json')
# Reviewed LF bytes in Docs/ResearchPortal/PilotData.json.
ARCHIVE_SHA = 'fd4f6df3e8fceaaf2bc37eb3372c5e001a8d87f0ae4a00b6d84c801e987c383e'
CLASSIC = Path('Bin/Configs/StructTrainClassic')
PRIOR = CLASSIC/'TrainingReproducibility/PriorOrderControls/prior-NL22-native-order.json'
MANIFEST = CLASSIC/'Prepared/manifest.json'


def original_bytes(row):
    """The eleventh integer is a terminator. Each decision occupies its own line."""
    if not isinstance(row, dict) or set(row) != {'D', 'S', 'bits'}:
        raise ValueError('Iris2022: expected D, S and bits')
    for key in ('D', 'S'):
        values = row[key]
        if not isinstance(values, list) or len(values) != 5 or not all(type(v) is int and v > 0 for v in values):
            raise ValueError(f'Iris2022: expected five positive integers in {key}')
    bits = row['bits']
    if not isinstance(bits, str) or not re.fullmatch('[01]{150}', bits):
        raise ValueError('Iris2022: expected 150 decisions')
    header = '\t'.join(map(str, row['D'] + row['S'] + [0]))
    return (header + '\r\n' + '\r\n'.join(bits) + '\r\n').encode('ascii')


def author_records(root, author):
    folder = root/'Docs/ClassicStructTrainExperiments'/EXPERIMENT
    try:
        folder.lstat()
    except FileNotFoundError:
        data = (root/ARCHIVE).read_bytes().replace(b'\r\n', b'\n')
        if sha256(data).hexdigest() != ARCHIVE_SHA:
            raise ValueError(f'Unexpected archived Iris2022 data: {ARCHIVE}')
        rows = json.loads(data)['authorRecords']
        source = f'{ARCHIVE.as_posix()} · authorRecords (original directory absent)'
    else:
        # A missing stage or unreadable file inside an existing directory is fatal.
        rows = list(author())
        source = 'original output_data1.txt through output_data14.txt'

    if not isinstance(rows, list) or len(rows) != 14:
        raise ValueError('Iris2022: expected 14 complete stages')
    # Never open paths found in the manifests. The partial stage 15 is excluded.
    prefix = EXPERIMENT.as_posix().replace('/', '\\') + '\\'
    for path in (PRIOR, MANIFEST):
        entries = json.loads((root/path).read_bytes())['sources']
        for i, row in enumerate(rows, 1):
            name = f'output_data{i}.txt'
            raw = original_bytes(row)
            matches = [item for item in entries if item['path'] == prefix + name]
            if (len(matches) != 1 or matches[0]['bytes'] != len(raw)
                    or matches[0]['sha256'] != sha256(raw).hexdigest()):
                raise ValueError(f'Iris2022: {name} differs from {path.name} or is not uniquely indexed')
    return rows, source
