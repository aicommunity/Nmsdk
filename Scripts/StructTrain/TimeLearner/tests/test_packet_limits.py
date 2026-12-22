import unittest

from ..common_temporal_allocation import labelled_controls
from ..packet_project_allocation import physical_request
from ..limits.protocol import (EXACT, NO, TOLERANT, UNGRADED, YES, allocation, assign,
                               classify, completions, fixed, score)


class TestLimits(unittest.TestCase):
    target = (20, 140, 340, 520)

    def test_moving_end_distance(self):
        from ..limits.edges import distance
        self.assertEqual(distance(self.target,[80,200,400,580]),0)
        self.assertEqual(distance(self.target,[50,200,400,580]),30)
        self.assertEqual(distance(self.target,[80,200,400,570]),10)

    def test_presentation_source_has_no_goal_or_private_fields(self):
        from ..limits.labelled_reader import design
        rows = [dict(role='train',label=YES,ticks=[20,140,340,520]),
                dict(role='train',label=NO,ticks=[20,141,340,520]),
                dict(role='calibration',label=NO,ticks=[20,200,360,520])]
        spec = dict(version=3,rule=EXACT,plastic=True,rows=rows)
        task = dict(target=[],calibration=spec)
        self.assertEqual(design(task),(rows,[]))
        for invalid in [dict(task,target=list(self.target)),dict(task,calibration=dict(spec,sourceIsi=[1])),
                        dict(task,calibration=dict(spec,rows=rows+[rows[-1]])),
                        dict(task,calibration=dict(spec,rows=[rows[0],rows[2],rows[1]])),
                        dict(task,calibration=dict(spec,rows=[dict(rows[0],target_id='known'),*rows[1:]]))]:
            with self.assertRaises(ValueError):
                design(invalid)

    def test_parameter_draws(self):
        from ..limits.sensitivity import factors
        x = factors('draw3',8)
        self.assertEqual(x,factors('draw3',9)[:8])
        self.assertTrue(all(.96<=v<=1.04 for v in x))
        self.assertNotEqual(x,factors('draw4',8))
        self.assertEqual(factors('common',8),[1.01]*8)

    def test_retained_quartet_and_replacement(self):
        from ..limits.stream_trial import evaluate
        fit = dict(target=self.target,rule=TOLERANT)
        plan = dict(kept=[20,140,200,340,520],planned=[list(self.target)],n=20000)
        _,a = evaluate(fit,plan,True,[512,539,580])
        self.assertEqual((a['retained'],a['hit'],a['extra'],a['repeat']),(1,1,2,1))
        _,b = evaluate(fit,plan,False,[539])
        self.assertEqual((b['retained'],b['actual'],b['extra']),(0,0,1))
        plan['kept']=[20,144,340,520]
        _,c = evaluate(fit,plan,True,[539])
        self.assertEqual((c['retained'],c['actual'],c['accidental'],c['planned_hit']),(0,1,1,1))

    def test_stream_is_independent_of_method(self):
        from ..limits.stream_trial import stream
        a = stream(self.target,'mixed',20,22122026)
        b = stream(self.target,'noise',20,22122026)
        self.assertEqual(a['noise'],b['noise'])
        self.assertEqual(len(a['planned']),80)
        self.assertTrue(all(v-u>=40 for u,v in zip(a['kept'],a['kept'][1:])))
        self.assertEqual(len(a['kept'])+len(a['dropped']),320+len(a['noise']))

    def test_explicit_development_cases(self):
        from ..limits.labelled_reader import design
        job = dict(method='A',target=self.target,calibration=dict(version=2,rule=TOLERANT,
                   training=[[20,75,231,520]],rows=[dict(ticks=[20,142,344,520],label=YES)],
                   stem=dict(gain=2.21,turn_on=.019)))
        rows,_ = design(job)
        self.assertEqual([x['role'] for x in rows[-2:]],['train','calibration'])
        self.assertEqual(rows[-2]['label'],NO)
        for bad in ([20,142,344,520],[20,140,324,520],[20,130,330,520]):
            job['calibration']['training']=[bad]
            with self.assertRaises(ValueError):
                design(job)
        job['calibration']['training']=[[20,75,231,520]]
        job['method']='D'
        with self.assertRaises(ValueError):
            design(job)

    def test_training_and_calibration_are_disjoint(self):
        from ..limits.labelled_reader import design
        job = dict(target=[20,60,100,520], calibration=dict(version=2,rule=TOLERANT,
                   rows=[dict(ticks=[20,63,108,520],label=YES)]))
        rows,skip = design(job)
        self.assertEqual((len(rows),len(skip)),(6,12))
        for t,label in [([20,60,110,520],YES),([20,60,121,520],NO),([20,63,108,520],NO)]:
            job['calibration']['rows'] = [dict(ticks=t,label=label)]
            with self.assertRaises(ValueError):
                design(job)

    def test_weakest_positive_and_negative_tail(self):
        from ..limits.labelled_reader import bounds
        rows = [dict(label=v) for v in (YES,NO,YES)]
        measured = [dict(early=.1,late=.55,tail=.1),dict(early=.1,late=.25,tail=.4),
                    dict(early=.1,late=.35,tail=.2)]
        result = bounds(rows,measured)
        self.assertEqual((result['lower_row'],result['upper_row']),(1,2))
        self.assertEqual((result['low'],result['high']),(.4,.35))

    def test_inclusive_boundaries(self):
        for d, wanted in ((0,YES),(1,YES),(10,YES),(11,UNGRADED),(29,UNGRADED),(30,NO)):
            ticks = (20,140+d,340-d,520)
            self.assertEqual(classify(self.target, ticks, TOLERANT), (d,wanted))
            self.assertEqual(classify(self.target, ticks, EXACT), (d,NO if d else YES))
        for t in ((20,60,100,520),(20,61,102,520),(20,61,480,520)):
            self.assertEqual(fixed(t),t)
        for t in ((20,59,101,520),(20,61,100,520),(20,60,481,520),(20,60,100,521)):
            with self.assertRaises(ValueError):
                fixed(t)

    def test_unavailable_neighbours(self):
        p,skip = labelled_controls((20,60,100,520), TOLERANT)
        self.assertEqual(len(skip),12)
        self.assertEqual([x[1] for x in p],[YES,YES,YES,NO,NO])
        self.assertEqual([x[0] for x in p[1:]],[(20,60,110,520),(20,70,110,520),
                                                 (20,60,130,520),(20,90,130,520)])

    def test_no_leakage(self):
        t = self.target
        x = (20,149,333,520)
        y = (20,170,340,520)
        rows = [('train','target',t),('calibration','interior',x),('test','border',y)]
        self.assertEqual([r.label for r in allocation('x',t,TOLERANT,rows)],[YES,YES,NO])
        for bad in (rows+[('test','reused',x)], [('test','target',t)],
                    [('train','ambiguous',(20,152,340,520))]):
            with self.assertRaises(ValueError):
                allocation('x',t,TOLERANT,bad)
        with self.assertRaises(ValueError):
            allocation('x',t,TOLERANT,rows,[(120,249,433,620)])

    def test_single_response_and_tails(self):
        for spikes in ([520],[1020]):
            self.assertTrue(score(YES,520,spikes)['correct'])
        for spikes in ([],[519],[1021],[520,544],[410,544],[520,1021]):
            self.assertFalse(score(YES,520,spikes)['correct'])
        self.assertIsNone(score(UNGRADED,520,[522])['correct'])
        self.assertTrue(score(NO,520,[2000])['false_response'])

    def test_insertion_and_shift(self):
        x = [120,240,350,440,620]
        self.assertEqual(completions(self.target,x,EXACT,embedded=True)[0]['label'],YES)
        self.assertFalse(completions(self.target,x,EXACT,embedded=False))
        self.assertFalse(completions(self.target,x[:3],EXACT,embedded=True))

    def test_matching(self):
        a = assign([4500,12500,20500],[4522,4800,4951,12516,20522])
        self.assertEqual(a['extra'],[4800,4951])
        self.assertEqual(a['missed'],[])
        self.assertEqual(assign([100,110],[120])['missed'],[100])
        self.assertEqual(assign([100,110],[99,120,128])['pairs'],((100,120),(110,128)))
        self.assertEqual(assign([100,110],[99])['extra'],[99])
        self.assertEqual(assign([100],[600,601])['extra'],[601])

    def test_untagged_inputs(self):
        self.assertEqual(physical_request([[20,41],[20,120,171,522,620]]),
                         {'version':2,'windows':[[20,41],[20,120,171,522,620]]})
        for bad in ([],[[]],[[20,40]],[[20,20]],[[10,9]],[[1.5,50]],[[29981]],[[True]]):
            with self.assertRaises(ValueError):
                physical_request(bad)
