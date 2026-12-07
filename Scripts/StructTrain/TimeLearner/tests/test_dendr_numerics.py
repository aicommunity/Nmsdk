"""Analytic integration limits on synthetic graphs, never Native evidence."""
from copy import deepcopy
import struct
import unittest

from ..dendr_numerics import integration_bounds
from ..model_identity import canonical_model_sha256 as digest


def scalar(value):
    data = dict(type='boolean', value=value) if type(value) is bool else dict(
        type='binary64', value=struct.pack('>d', value).hex())
    return dict(binding=False, data=data)


def example(frequency=2000, capacity=25e-12, synapses=0, average=False):
    channel = dict(path='$.ExcChannel', frequency_hz=str(frequency), parameters={
        k:scalar(v) for k,v in dict(Capacity=capacity, Resistance=1e7, RestingResistance=1e7,
                                   FBResistance=1e7, UseAverageSynapsis=average).items()})
    nodes = [channel]; bindings = []
    for i in range(synapses):
        path = f'$.Synapse{i}'
        nodes.append(dict(path=path, frequency_hz=str(frequency), parameters={k:scalar(v) for k,v in
            dict(SecretionTC=.001, DissociationTC=.001, Resistance=86e6, Weight=1., UsePulseSignal=True,
                 UsePresynapticInhibition=False).items()}))
        bindings.append(dict(kind='property_pointer', target='$.ExcChannel:SynapticInputs',
                             source=path+':Output', slot=str(i)))
    model = dict(schema_version=2, nodes=nodes, bindings=bindings, caches=[])
    return dict(model=model, sha256=digest(model), valid=True, diagnostics=[])


class NumericalBoundsTests(unittest.TestCase):
    def test_strict_stability_excludes_the_exact_gain_two_boundary(self):
        result = integration_bounds(example())[0]
        self.assertEqual(result['maximum_step_gain'], 2.)
        self.assertFalse(result['strictly_stable_bound'])
        finer = integration_bounds(example(frequency=20000))[0]
        self.assertAlmostEqual(finer['maximum_step_gain'], .2)
        self.assertTrue(finer['strictly_stable_bound'])

    def test_actual_synaptic_averaging_changes_the_conductance_bound(self):
        single = integration_bounds(example(capacity=1e-9, synapses=1))[0]
        summed = integration_bounds(example(capacity=1e-9, synapses=2))[0]
        average = integration_bounds(example(capacity=1e-9, synapses=2, average=True))[0]
        self.assertEqual(average['maximum_conductance'], single['maximum_conductance'])
        self.assertEqual(summed['maximum_conductance'], 2*single['maximum_conductance'])
        self.assertAlmostEqual(single['maximum_step_gain'], (1+1e7/86e6)**2/20)

    def test_secretion_overshoot_is_bounded_instead_of_assuming_unit_conductance(self):
        result = integration_bounds(example(frequency=750, capacity=1e-9, synapses=1))[0]
        self.assertAlmostEqual(result['maximum_conductance'], 2/86e6)

    def test_changed_identity_or_unsupported_synapse_cannot_admit_frequency(self):
        identity = example(capacity=1e-9, synapses=1)
        changed = deepcopy(identity); changed['model']['nodes'][0]['frequency_hz'] = '20000'
        with self.assertRaisesRegex(ValueError, 'model_identity'):
            integration_bounds(changed)
        changed = deepcopy(identity)
        changed['model']['nodes'][1]['parameters']['UsePulseSignal'] = scalar(False)
        changed['sha256'] = digest(changed['model'])
        with self.assertRaisesRegex(ValueError, 'unsupported_synapse_drive'):
            integration_bounds(changed)


if __name__ == '__main__':
    unittest.main()
