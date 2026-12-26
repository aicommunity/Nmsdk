"""Verify the complete Iris 51 -> 61 GUI run against an independent console replay."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import struct
import xml.etree.ElementTree as ET
import zlib

from catalog_acceptance import load, verify_archive
from catalog_inventory import bin_dir, root
from research_checkpoint import NUMBERS, SIGNALS, digest


NAME = 'epoch-51-61'
ERRORS = [29, 21, 13, 13, 12, 11, 15, 22, 29, 39, 45, 46, 51, 48]
# ExperimentArchive::serializeTrace, historical protocol 2, traceVersion 2.
# Qt big endian: time, summed potential, output, seven length-prefixed arrays.
SAMPLE = struct.Struct('>dddI5dI5dI5dIIII')


def trace_answers(path):
    """Read each individual Qt-compressed trace, including the final response."""
    with path.open('rb') as stream:
        for i in range(2100):
            size, uncompressed = struct.unpack('>II', stream.read(8))
            assert 4 < size < 16777216 and 0 < uncompressed < 16777216, i
            block = zlib.decompress(stream.read(size - 4))
            count, = struct.unpack_from('>I', block)
            assert count in (1334, 1335) and len(block) == uncompressed == 4 + SAMPLE.size * count, i
            spike = False
            for sample in SAMPLE.iter_unpack(memoryview(block)[4:]):
                assert (sample[3], sample[9], sample[15]) == (5, 5, 5) and not any(sample[-4:]), i
                spike |= sample[2] > 0.001
            yield int(spike)
        assert not stream.read(1), 'Extra trace after the 2100th response'


def read_console(folder):
    """Keep the possible partial stage after 1456 model seconds out of the comparison."""
    stages = []
    tail = 0
    files = sorted(folder.glob('output_data*.txt'), key=lambda f: int(f.stem.removeprefix('output_data')))
    assert len(files) in (14, 15), files
    for i, file in enumerate(files, 1):
        assert file.name == f'output_data{i}.txt'
        lines = file.read_bytes().splitlines()
        assert len(lines) >= 3, file
        structure = list(map(int, lines[1].split()))
        assert len(structure) == 10 and set(lines[3:]) <= {b'0', b'1'}, file
        bits = list(map(int, lines[3:]))
        if i == 15:
            assert len(bits) < 150, 'Unanticipated complete 15th stage'
            tail = len(bits)
        else:
            assert len(bits) == 150, file
            stages.append((structure, bits))
    return stages, tail


def differences(a, b):
    assert len(a) == len(b) == 150 and set(a + b) <= {0, 1}
    return [i for i, (x, y) in enumerate(zip(a, b), 1) if x != y]


def errors(bits):
    return sum(bits[:50]) + sum(bits[100:]), 50 - sum(bits[50:100])


def comparisons(folder):
    with (folder / 'comparison.csv').open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.reader(stream))
    book = ET.parse(folder / 'comparison.xml')
    sheets = {sheet.attrib['{urn:schemas-microsoft-com:office:spreadsheet}Name']:
              [[cell.text or '' for cell in row.findall('./{*}Cell/{*}Data')]
               for row in sheet.findall('./{*}Table/{*}Row')]
              for sheet in book.findall('./{*}Worksheet')}
    # The comparison sheet ends with a separate explanatory note.
    xml = sheets['Comparison']
    assert len(rows) == 15 and rows == xml[:-1] and len(xml[-1]) == 1, 'CSV / Excel mismatch'
    charts = [sheets[f'Data {n}'][2:] for n in range(1, 6)]
    assert all(len(chart) == 14 for chart in charts), 'Incomplete chart'
    for i, row in enumerate(rows[1:]):
        assert charts[0][i] == row[:3] + row[4:5], i
        assert charts[1][i] == [row[0], row[15], row[16]], i
        assert charts[2][i] == [row[0], row[8], row[9]], i
        assert charts[3][i] == [row[0], *row[10].split()], i
        assert charts[4][i] == [row[0], *row[11].split()], i
    return rows[1:]


def verify(folder, console):
    result = load(folder / 'result.json')
    assert result['job'] == 'epoch-full' and result['code'] == 0 and not result['issues']
    run = verify_archive(folder)
    study = run['study']
    assert run['complete'] and run['pattern'] == study['name'] == NAME and not study['partial']
    assert study['protocol'] == 2 and study['stages'] == len(run['stages']) == 14
    assert len(run['history']) == 70 and run['irisTraces'] == 2100 and run['traceVersion'] == 2
    params = run['conditions']
    assert params == study['baseline'] and params['step'] == 0.0005
    assert params['frequency'] == 1.5 and params['threshold'] == 0.0115
    assert not any(params[k] for k in ('HistoricalCompatibility', 'RefinedSynapseLock',
                                        'UseDiscreteStart', 'normalization'))
    catalogue = load(bin_dir / 'Configs/StructuralTraining/Catalog/catalog.json')
    card = next(row for row in catalogue['projects'] if row['name'] == NAME)
    for name, sha in card['files'].items():
        source = folder / Path(card['path']).parent / name
        assert hashlib.sha256(source.read_bytes().replace(b'\r\n', b'\n')).hexdigest() == sha, name
    for key in ('recorded', 'authorStages', 'references'):
        assert study[key] == card[key], key
    old = load(root / 'Reports/StructTrainAutoPreset/measurements.json')
    controls = [row['answers'] for row in old if row['name'].startswith(NAME + '-r')]
    assert len(controls) == 3 and controls[0] == controls[1] == controls[2]
    stages, tail = read_console(console)
    archive = folder / 'roundtrip0'
    table = comparisons(archive)
    traces = list(trace_answers(archive / 'iris-traces.bin'))
    rows = []
    for index, stage in enumerate(run['stages']):
        i = index + 1
        raw, bits = stages[index]
        graph = run['history'][5 * i - 1]['graph']
        assert stage['epoch'] == i and raw == stage['D'] + stage['S'], i
        assert graph['lengths'] + graph['synapses'] == raw, i
        assert bits == stage['bits'] == traces[index * 150:i * 150], i
        fp, fn = errors(bits)
        assert [fp, fn, fp + fn] == [stage['fp'], stage['fn'], stage['errors']], i
        assert fp + fn == ERRORS[index] and (bits[50], bits[60]) == (stage['51'], stage['61']), i

        previous = controls[0][index]
        reference = study['recorded'][index]
        assert previous['structure'] == reference['D'] + reference['S'], i
        assert previous['answers'] == list(map(int, reference['bits'])), i
        changed = differences(bits, previous['answers'])
        assert changed == ([73] if i == 1 else []), (i, changed)
        # In the original build only 4 of 13 synapses were initialized on branch 1.
        old_graph = previous['structure']
        assert len(old_graph) == 10
        graph_delta = [[k, a, b] for k, (a, b) in enumerate(zip(old_graph, raw), 1) if a != b]
        assert graph_delta == ([[6, 14, 13]] if i == 1 else []), (i, graph_delta)
        paper = study['authorStages'][index]
        author_bits = list(map(int, paper['bits']))
        author_delta = differences(bits, author_bits)
        author_error = sum(errors(author_bits))
        old_error = sum(errors(previous['answers']))
        fields = [i, author_error, old_error, '', fp + fn, fp + fn - old_error, fp, fn,
                  bits[50], bits[60], *(' '.join(map(str, row)) for row in
                                         (stage['D'], stage['S'], reference['D'], reference['S'])),
                  len(changed), previous['answers'][50], previous['answers'][60],
                  ' '.join(map(str, paper['D'])), ' '.join(map(str, paper['S'])), len(author_delta)]
        assert list(map(str, fields)) == table[index], (i, fields, table[index])
        rows.append(dict(stage=i, errors=fp + fn, fp=fp, fn=fn, response51=bits[50], response61=bits[60],
                         priorErrors=old_error, changed=changed, changedStructure=graph_delta,
                         paperErrors=author_error,
                         paperDifferences=len(author_delta)))

    return dict(stages=rows, traces=len(traces), iterations=len(run['history']),
                modelSeconds=study['modelSeconds'], excludedConsoleAnswers=tail,
                numerical=digest({k: run[k] for k in NUMBERS}),
                signals={k: run['sha256'][k] for k in SIGNALS})


if __name__ == '__main__':
    if not __debug__:
        raise SystemExit('Run the verifier without -O')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('folder', type=Path, help='study_checks output directory ending in epoch-full')
    parser.add_argument('console', type=Path, help='Independent control directory with output_dataN.txt')
    parser.add_argument('--baseline', type=Path, help='Compare all numbers and signal hashes to a prior JSON result')
    args = parser.parse_args()
    if args.console.resolve().is_relative_to(args.folder.resolve()):
        parser.error('Select the independent console directory outside the GUI results')
    evidence = verify(args.folder, args.console)
    if args.baseline:
        assert evidence == load(args.baseline), 'Result changed since baseline'
    print(json.dumps(evidence, indent=2))
