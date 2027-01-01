"""Check the evidence from the technical trial without rerunning the scientific models."""
from pathlib import Path
import unittest

from layout import load, sha

DOCS = Path(__file__).resolve().parents[1]/'Docs/ResearchPortal'


class SavedChecks(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.proof = load(DOCS/'ReopeningChecks.json')

    def test_scope_and_retry(self):
        p = self.proof
        self.assertEqual(p['projects'], 340)
        self.assertEqual(p['consoleSeconds'], 0.01)
        self.assertEqual(p['retried'], ['Bin/Configs/SpikeSamples/NM-Neurons/CableModel/'
                                        'CableNeuronMulti_Lengths_ver94/project.ini'])
        self.assertEqual(set(p['trials']['linux']), {'pilot.json', 'rest.json'})
        self.assertEqual(set(p['trials']['windows']), {'pilot.zip', 'rest.zip', 'retry01.zip', 'batch01.zip'})
        self.assertTrue(all(sha(h) for group in p['trials'].values() for h in group.values()))
        self.assertTrue(sha(p['details']))
        for key in ('guiReopen', 'exactResume', 'scientificAcceptance', 'releaseAuthorized'):
            self.assertIs(p[key], False)

    def test_generated_and_restored_graphs(self):
        p = self.proof
        self.assertEqual((p['input']['nodes'], p['input']['links'], p['input']['parameters']),
                         (9372, 9263, 133144))
        self.assertEqual((p['overrides'], p['overridesPreserved'], p['input']['sameValues']), (24, 24, 316))
        for os, trial in (('windows', 'winChanges'), ('linux', 'linuxChanges')):
            r = p[trial]
            self.assertEqual(r['counts'], dict(unchanged=74, additionsOnly=263, removalsOrReplacements=3))
            self.assertEqual((p[os]['nodes'], p[os]['links']), (84540, 90770))
            self.assertEqual((p[os]['sameNodes'], p[os]['sameValues'], r['frequencyEqual']), (340, 340, 340))
            for group, values in [('nodes', (75169, 1)), ('links', (81567, 60))]:
                self.assertEqual((r[group]['added']['items'], r[group]['removed']['items']), values)
                self.assertEqual(p['input'][group] + values[0] - values[1], p[os][group])
            self.assertEqual(r['nodes']['changed']['items'], 0)
            prefix = 'Bin/Configs/SpikeSamples/'
            changes = r['exceptions']
            a = changes[prefix+'Classifier/SpikeIrisClassifier/Project.ini']
            b = changes[prefix+'StructTrain/SpikeAnsTrainer/project.ini']
            self.assertEqual(a['linksDigest'], b['linksDigest'])
            self.assertEqual((a['added'], a['removed']), (12, 30))
            x = changes[prefix+'StructTrain/XOR/Project.ini']
            self.assertEqual(x['added'] + x['removed'], 0)
            self.assertEqual(x['nodes']['removed'], ['Model.Classifier.OrNeuron1.Soma1.InhSynapse1'])

    def test_platform_comparison(self):
        r = self.proof['platforms']
        self.assertEqual(r['counts'], {'unchanged': 340})
        self.assertEqual((r['nodeOrderEqual'], r['linkOrderEqual'], r['frequencyEqual']), (340, 340, 340))
        self.assertEqual(r['parameters']['added']['items'] + r['parameters']['removed']['items'], 0)
        self.assertEqual(r['parameters']['changed'], dict(items=610, projects=22))
        self.assertEqual((r['changedNumbers'], r['otherParameters']), (634, 0))
        self.assertAlmostEqual(r['maxRelative'], 3.1395871421181476e-13, delta=1e-25)
        self.assertEqual(r['changedFields'], dict(Capacity=314, Resistance=238, AutoPresetCapacity=22,
                                                  AutoPresetResistance=20, InitialSomaPotential=16))
        cases = ('22', '37', '51', '60', '61', '64', '90', '111', '129', '134', 'mean')
        self.assertEqual(r['affectedProjects'], sorted(
            f'Bin/Configs/StructTrainAutoPreset/Comparison/{case}/{variant}/project.ini'
            for case in cases for variant in ('B', 'C')))
        self.assertEqual(r['exceptions'], {})
        self.assertEqual(self.proof['winChanges']['exceptions'], self.proof['linuxChanges']['exceptions'])


if __name__ == '__main__':
    unittest.main()
