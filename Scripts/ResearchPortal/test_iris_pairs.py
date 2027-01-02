"""Independent witnesses for the input contrasts in publication task 30.05."""
from decimal import Decimal
import json
from pathlib import Path
import re
import unittest
from xml.etree import ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
PROFILES = ROOT/'Bin/Configs/StructuralTraining/Catalog/Profiles'
PORTAL = ROOT/'App/ResearchPortal'
OBJECTS = (51, 61, 134)


def inputs(name):
    """Object numbers are one-based in the input files, before any UI reordering."""
    lines = (PROFILES/name/'input_data.txt').read_text(encoding='ascii').splitlines()
    rows = [line.split() for line in lines]
    if len(rows) != 150 or any(len(row) != 5 for row in rows):
        raise ValueError(name)
    return {str(i): [round(Decimal(s)*1_000_000) for s in rows[i-1]] for i in OBJECTS}


def witness():
    base = inputs('Stage01')
    rows = {k: [values] for k, values in base.items()}
    for n in range(1, 15):
        if inputs(f'Stage{n:02d}') != base:
            raise ValueError(f'Unexpected stage-specific input at {n}')
        for k, values in inputs(f'Lag{n:02d}').items():
            rows[k].append(values)
    return rows


class IrisPairs(unittest.TestCase):
    def test_selected_delays_in_microseconds(self):
        reader = (PORTAL/'web/research.js').read_text(encoding='utf-8')
        [raw] = re.findall(r'const irisDelaysUs=(\{.*?\n\});', reader, re.S)
        rows = json.loads(raw)
        self.assertEqual(rows, witness())
        self.assertEqual({row[-1] - obj[0][-1] for obj in rows.values() for row in obj[1:]}, {250, 750})
        self.assertEqual([rows['61'][i][-1] for i in (0, 5, 6)], [200000, 200250, 200750])

    def test_fifth_front_witness(self):
        # Reading the fifth column as double must give the same value after
        # conversion to integral microseconds. Do not assume this for other inputs.
        changed = 0
        for n in range(1, 15):
            profiles = [(PROFILES / f'{tag}{n:02d}' / 'input_data.txt').read_text('ascii').splitlines()
                        for tag in ('Stage', 'Lag')]
            for obj in OBJECTS:
                a, b = [Decimal(lines[obj-1].split()[4]) for lines in profiles]
                self.assertEqual(float(a), 0.2)
                self.assertIn(float(b), (0.20025, 0.20075))
                for delay in (a, b):
                    self.assertEqual(float(delay), round(delay*1_000_000)/1e6)
                start = (obj-1)*1334
                elapsed = lambda k: (start+k)*500/1e6-start*500/1e6
                def earliest(value):
                    return next(k for k in range(598, 605) if elapsed(k) >= 0.1+float(value))
                self.assertEqual(earliest(a), 601)
                self.assertEqual(earliest(b), 602 if float(b) == 0.20075 else 601)
                changed += earliest(a) != earliest(b)
        self.assertEqual(changed, 26)

    def test_each_record_is_one_reference_for_two_projects(self):
        controls = json.loads((PORTAL/'data/Iris2022.json').read_bytes())['authorRecords']
        catalog = json.loads((PROFILES.parent/'catalog.json').read_bytes())
        projects = {p['name']: p for p in catalog['projects']}
        paper = json.loads((PORTAL/'web/ScienceCatalog.json').read_bytes())
        [case] = [x for w in paper['works'] for x in w['experiments'] if x['id'] == '30.05']
        names = []
        self.assertEqual(len(controls), 14)
        for n, record in enumerate(controls, 1):
            self.assertEqual(record['D'][-1], 1)
            for family in ('Stage', 'Lag'):
                key = f'replay-{family.lower()}-{n:02d}'
                names.append('structural:variant:' + key)
                folder = PROFILES/f'{family}{n:02d}'
                self.assertEqual(projects[key]['path'], (folder/'project.ini').relative_to(ROOT/'Bin/Configs').as_posix())
                self.assertEqual(projects[key]['recorded'], [record])
                for xml in ('Model_00.xml', 'Parameters_00.xml'):
                    root = ET.parse(folder/xml)
                    self.assertEqual(root.findtext('.//IsNeedToTrain'), '0')
                    for tag, field in (('DendriteLength', 'D'), ('NumSynapse', 'S')):
                        values = list(map(int, root.findtext('.//'+tag).split()))
                        self.assertEqual(values, record[field], (key, xml, tag))
        self.assertCountEqual(names, case['variants'])

    def test_matched_profiles_change_only_input_in_the_solver(self):
        for n in range(1, 15):
            left, right = (PROFILES/f'{family}{n:02d}' for family in ('Stage', 'Lag'))
            for name in ('Model_00.xml', 'Parameters_00.xml', 'Interface.xml', 'project.ini'):
                self.assertEqual((left/name).read_bytes(), (right/name).read_bytes())
            self.assertNotEqual((left/'input_data.txt').read_bytes(), (right/'input_data.txt').read_bytes())
            self.assertIn(b'<GlobalTimeStep>2000</GlobalTimeStep>', (left/'project.ini').read_bytes())

    def test_reject_same_error_total(self):
        from iris_measure import HEADER, RESPONSES
        from iris_pairs import compare, DOC, ARCHIVE, read_json
        control = read_json(DOC/'IrisPairs.json', 'Windows controls')['projects']['Stage05']
        ref = read_json(ARCHIVE, 'archive')['authorRecords'][4]
        graph = ''.join(str(v)+'\t' for v in control['D'] + control['S'])
        bits = list(control['bits'])
        a, b = [bits.index(v, 50, 100) for v in '01']
        bits[a], bits[b] = bits[b], bits[a]
        self.assertEqual(sum(int(v) != int(51 <= i <= 100) for i, v in enumerate(bits, 1)), control['errors'])
        raw = '\n'.join([HEADER, graph, RESPONSES, *bits, '']).encode()
        with self.assertRaisesRegex(ValueError, f'Stage05: object {min(a, b)+1},'):
            compare('Stage05', raw, control, ref)

    def test_linux_recognition(self):
        from iris_measure import HEADER, RESPONSES
        from iris_pairs import ARCHIVE, DOC, NAMES, compare, digest, read_json
        build = read_json(DOC/'CoherentBuild.json', 'paired build')
        windows = read_json(DOC/'IrisPairs.json', 'Windows controls')
        linux = read_json(DOC/'IrisPairsLinux.json', 'Linux controls')
        archive = read_json(ARCHIVE, 'archive')['authorRecords']
        self.assertEqual((linux['version'], linux['os'], linux['seconds']), (build['version'], 'linux', 101))
        self.assertEqual(linux['console'], build['systems']['linux']['programs'][
            'Bin/Platform/Linux/NeuroModelerConsole'])
        self.assertEqual(set(linux['projects']), set(NAMES))
        for name in NAMES:
            row = linux['projects'][name]
            control = windows['projects'][name]
            graph = ''.join(str(v)+'\t' for v in row['D'] + row['S'])
            raw = '\n'.join([HEADER, graph, RESPONSES, *row['bits'], '']).encode()
            self.assertEqual(digest(raw), row['sha256'])
            measured = compare(name, raw, control, archive[int(name[-2:])-1])
            self.assertEqual(row, dict(inputs=control['inputs'], output=control['output'], **measured))

    def test_measured_decisions(self):
        from iris_measure import HEADER, RESPONSES, read_console
        from iris_protocol import FILES, digest, read_json
        reports = ROOT/'Docs/ResearchPortal'
        record = read_json(reports/'IrisPairs.json', 'controls')
        distribution = read_json(reports/'CoherentBuild.json', 'build')
        self.assertEqual((record['os'], record['version'], record['seconds']), ('windows', '0.0.0.21', 101))
        self.assertEqual(distribution['version'], record['version'])
        self.assertEqual(record['console'], distribution['systems']['windows']['programs'][
            'Bin/Platform/Win/NeuroModelerConsole.exe'])
        js = (PORTAL/'web/research.js').read_text(encoding='utf-8')
        [raw] = re.findall(r'const irisControls=(\{.*?\n\});', js, re.S)
        series = json.loads(raw)
        self.assertEqual(set(series), {'Stage05', 'Lag05', 'Stage06', 'Lag06'})
        self.assertEqual(set(record['projects']), set(series))
        archive = read_json(PORTAL/'data/Iris2022.json', 'individual answers')['authorRecords']
        for name, row in record['projects'].items():
            ref = archive[int(name[-2:])-1]
            self.assertEqual((row['D'], row['S']), (ref['D'], ref['S']))
            keys = (*FILES, 'patterns.json') if name.startswith('Lag') else FILES
            self.assertEqual(row['inputs'], {k: digest((PROFILES/name/k).read_bytes().replace(b'\r\n', b'\n'))
                                             for k in keys})
            self.assertEqual(row['output'], 'output_data1.txt')
            self.assertEqual(series[name], row['bits'])
            graph = ''.join(str(v)+'\t' for v in row['D']+row['S'])
            lines = [HEADER, graph, RESPONSES, *row['bits'], '']
            data = '\r\n'.join(lines).encode()
            self.assertEqual(digest(data), row['sha256'])
            self.assertEqual(read_console(data, name), {k: row[k] for k in ('D', 'S', 'bits')})
            self.assertEqual(row['changed'], [i for i, (a, b) in enumerate(zip(ref['bits'], row['bits']), 1)
                                              if a != b])
            self.assertEqual(row['errors'], sum(int(v) != int(51 <= i <= 100) for i, v in enumerate(row['bits'], 1)))


if __name__ == '__main__':
    unittest.main()
