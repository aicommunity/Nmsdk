"""An analytic impulse response and fail-closed checks for a shared attachment."""
from math import comb
from unittest import TestCase

from Scripts.StructTrain.TimeLearner import dendr_shared_step as step
from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError


def fixture():
    # A single conductance sample at t=2. Subsequent passive filters have
    # a closed-form negative binomial response, independent of the recurrence.
    n, alpha = 24, .375
    peak = alpha * 1.25 * .25

    def trace(length):
        return [0., 0.] + [peak * comb(k+length, length) * alpha**length *
                            (1-alpha)**k for k in range(n-2)]

    quiet = [0.]*n
    active = list(quiet)
    active[2] = .25
    muted = list(quiet)
    muted[4], muted[13] = .1, .2

    def whole(length):
        return [m+d for m,d in zip(muted, trace(length))]

    base = trace(4)
    left = [v*.4 for v in base[1:]+[0.]]
    right = [v*.4 for v in [0.]+base[:-1]]
    data = dict(traces=[base,right,left,list(base)],conductances=[active,quiet,quiet],
                muted=muted, original=whole(3), restored=whole(3), current=whole(4),
                length=4, middle=2, anchor=12, valley=18, split=10, alpha=alpha,
                resistance=1.)
    return data, whole(5)


def screen(x):
    return dict(status='requires_Cal_foils',Test_used=False,early_tick=4,
                post_last_tick=13,early_maximum=x[4],post_last_maximum=x[13])


class SharedStep(TestCase):
    def test_one_step_matches_analytic_kernel(self):
        data,expected = fixture()
        proposal,values = step.predict(**data)
        self.assertEqual((proposal['windows'],proposal['new_length']), (1,5))
        self.assertLess(max(abs(v-y) for v,y in zip(values,expected)),1e-14)
        self.assertFalse(proposal['contrast']['individual_assignment'])
        self.assertEqual(proposal['contrast']['full']['tick'],8)
        verdict = step.assess(proposal,screen(expected))
        self.assertTrue(verdict['matches'])
        for key in ('calibration_complete','training_certificate','test_used','next_windows'):
            self.assertFalse(verdict[key])

    def test_active_contact_only_transmits_the_difference(self):
        # The common local drive cancels, even when conductance changes.
        g = [.25,.5,0.]
        a = [.3,.1,.4]
        b = [.2,.5,.4]
        diff = step._gate([u-v for u,v in zip(a,b)],g,.25,1.)
        for u,v,d in zip(step._gate(a,g,.25,1.,True),step._gate(b,g,.25,1.,True),diff):
            self.assertAlmostEqual(u-v,d)
        self.assertAlmostEqual(diff[0],.25*1.25*.1)
        self.assertAlmostEqual(diff[1],(1-.25*1.5**2)*diff[0]-.25*1.5*.4)

    def test_damage_or_change_in_the_controls_blocks_a_proposal(self):
        for key in ['restored','original','muted','current']:
            data,_ = fixture()
            data[key][-1] += .01
            with self.assertRaises(EvidenceError):
                step.predict(**data)
        for modify in (lambda d:d['traces'][3].pop(),lambda d:d['traces'][1].__setitem__(5,float('nan')),
                       lambda d:d['traces'][3].__setitem__(0,1.),
                       lambda d:d['conductances'][0].__setitem__(0,-.1),
                       lambda d:d.update(anchor=8),lambda d:d.update(valley=8)):
            data,_ = fixture()
            modify(data)
            with self.assertRaises(EvidenceError):
                step.predict(**data)

    def test_no_direction_from_a_single_pulse_or_an_unresolved_peak(self):
        for i in [1,2]:
            data,_ = fixture()
            data['traces'][i] = list(data['traces'][0])
            with self.assertRaises(EvidenceError):
                step.predict(**data)
        data,_ = fixture()
        data['traces'][0][9] = data['traces'][0][8]
        with self.assertRaises(EvidenceError):
            step.predict(**data)

    def test_positive_gap_alone_cannot_release_an_unfavorable_step(self):
        data,_ = fixture()
        # At tick 11 the added section increases the response on the tail.
        data.update(split=12,anchor=13)
        for key in ('muted','original','restored','current'):
            data[key][11] += .15
        proposal,_ = step.predict(**data)
        self.assertGreater(proposal['change']['early'],0.)
        self.assertGreater(proposal['change']['late'],0.)
        self.assertGreater(proposal['forecast']['late']['value'], proposal['forecast']['early']['value'])
        self.assertEqual(proposal['windows'],0)
        with self.assertRaises(EvidenceError):
            step.assess(proposal,{})

    def test_both_signs_peak_times_gap_and_magnitude_matter(self):
        data,x = fixture()
        proposal,_ = step.predict(**data)
        for updates in (dict(early_maximum=data['current'][4]),dict(post_last_maximum=.01),
                        dict(early_tick=3),dict(post_last_maximum=x[13]+1e-7)):
            result = step.assess(proposal,dict(screen(x),**updates))
            self.assertFalse(result['matches'])
            self.assertEqual(result['next_windows'],0)
        with self.assertRaises(EvidenceError):
            step.assess(proposal,dict(screen(x),Test_used=True))
