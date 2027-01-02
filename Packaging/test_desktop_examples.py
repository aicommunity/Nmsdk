"""Static 1.2.4.2 baseline, independent of the installed GUI and its runtime registry.

Compares source project paths and serialized Class names only. A matching name
does not establish that connections survive a round trip or that a model runs.
"""
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
CONFIG = 'Bin/Configs/'
SAMPLES = CONFIG + 'SpikeSamples/'
PROFILE = 'Scripts/Distribution/public_inputs.json'


def document(path):
    return json.loads((ROOT / path).read_bytes())


def entries(paths):
    return {p for p in paths if p.startswith(CONFIG) and p.lower().endswith('/project.ini')}


def path_digest(paths):
    return hashlib.sha256('\n'.join(sorted(paths)).encode()).hexdigest()


def release_groups():
    """Read the historical staging rule without importing or executing it."""
    script = ROOT / 'Installers/Neuro Modeler SDK/stage_release.py'
    rule, = [s.value for s in ast.parse(script.read_bytes()).body
             if isinstance(s, ast.Assign) and isinstance(s.targets[0], ast.Name)
             and s.targets[0].id == 'samples']
    prefix = 'Bin/' + ast.literal_eval(rule.elt.left)
    names = ast.literal_eval(rule.generators[0].iter)
    return {name: entries(p.relative_to(ROOT).as_posix()
                          for p in (ROOT / prefix / name).rglob('*.ini'))
            for name in names}


def classes(project):
    ini = ROOT / project
    name, = re.findall(rb'<ModelFileName>([^<]+)</ModelFileName>', ini.read_bytes())
    model = ini.with_name(name.decode('ascii'))
    names = set(re.findall(rb'\bClass="([^"]+)"', model.read_bytes()))
    if not names:
        raise ValueError('No model classes: ' + project)
    return {c.decode('ascii') for c in names}


class DesktopExamples(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.groups = release_groups()
        cls.inputs = document('Packaging/Inputs.json')
        cls.profile = document(PROFILE)
        cls.current = entries(row[1] for row in cls.inputs['files'])
        cls.registry = {name: lib for lib, name, _ in cls.profile['classes']}

    def test_release_inventory(self):
        self.assertEqual({k: len(v) for k, v in self.groups.items()},
                         {'NM-Neurons': 68, 'MC0-RCN': 39, 'MC-Muscles': 2})
        neurons = document(CONFIG + 'NeuronLab/catalog.json')['projects']
        self.assertEqual(self.groups['NM-Neurons'],
                         {SAMPLES + 'NM-Neurons/' + p['path'] for p in neurons})
        training = document(CONFIG + 'StructuralTraining/Catalog/catalog.json')['projects']
        structural = {CONFIG + p['path'] for p in training}
        self.assertEqual((len(training), len(structural)), (272, 270))
        old = structural.union(*self.groups.values())
        self.assertEqual(len(old), 379)
        self.assertEqual(len(self.current), 338)
        self.assertEqual(self.current, entries(self.profile['assets']))
        self.assertEqual(self.current, structural | self.groups['NM-Neurons'])
        self.assertEqual(old - self.current, self.groups['MC-Muscles'] | self.groups['MC0-RCN'])
        self.assertEqual(len(old - self.current), 41)
        # Exact relative paths, including Project.ini capitalization on Linux.
        self.assertEqual(path_digest(self.groups['MC0-RCN']),
                         '3e5b100b612b8f698c543c0708971382bd9bc57901980c1caf147d04391d15d3')
        self.assertEqual(path_digest(self.groups['MC-Muscles']),
                         '6eb193530189a0d3fe23b5b86c56c4961ee26574d007c455be099658ae779ff8')

    def test_public_class_names(self):
        data = (ROOT / PROFILE).read_bytes().replace(b'\r\n', b'\n')
        self.assertEqual(hashlib.sha256(data).hexdigest(), self.inputs['profileSha256'])
        for path in sorted(self.current):
            with self.subTest(path=path):
                self.assertFalse(classes(path) - self.registry.keys())

    def test_initial_baseline_muscles(self):
        used = set()
        for path in self.groups['MC-Muscles']:
            names = classes(path)
            self.assertFalse(names - self.registry.keys(), path)
            used.update(names)
        self.assertEqual({name: self.registry[name] for name in used},
                         {'NModel': 'PulseLibrary', 'NEyeMuscle': 'PulseLibrary',
                          'NPGenerator': 'PulseLibrary', 'UStatisticDoubleMatrix': 'BasicLib'})

    def test_initial_baseline_rcn_gaps(self):
        # Initial assessment only. Revisit when compatibility classes are added.
        absent = Counter()
        for path in self.groups['MC0-RCN']:
            missing = classes(path) - self.registry.keys()
            self.assertTrue({'NControlObjectSource', 'NManipulatorInput', 'NNewMotionElement',
                             'NIntervalSeparator', 'NPSynNeuronChannel'} <= missing, path)
            self.assertEqual(len(missing & {'NDCEngine', 'NPendulumAndCart'}), 1, path)
            absent.update(missing)
        self.assertEqual(len(absent), 19)
        self.assertEqual((absent['NDCEngine'], absent['NPendulumAndCart']), (19, 20))
        self.assertEqual((absent['N2AsfSimplestAfferentBranchedEngineControl'],
                          absent['NPNewSynNeuronMembrane']), (37, 13))


if __name__ == '__main__':
    unittest.main()
