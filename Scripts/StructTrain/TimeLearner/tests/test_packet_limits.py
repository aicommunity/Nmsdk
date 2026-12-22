import unittest

from ..common_temporal_allocation import labelled_controls
from ..packet_project_allocation import physical_request
from ..limits.protocol import (EXACT, NO, TOLERANT, UNGRADED, YES, allocation, assign,
                               classify, completions, fixed, score)


class TestLimits(unittest.TestCase):
    target = (20, 140, 340, 520)

    def test_fragment_teacher_uses_only_training_rows(self):
        from ..limits.history_panel import history_panel
        rows=[dict(ticks=list(self.target),label=YES,role='train'),
              dict(ticks=[20,110,340,520],label=NO,role='train')]
        panel=history_panel(rows)
        self.assertEqual(panel,history_panel(rows+[dict(ticks=[20,150,340,520],role='calibration',label=YES)]))
        self.assertEqual(len(panel),12)
        self.assertEqual(len({tuple(r['ticks']) for r in panel}),12)
        for r in panel:
            self.assertEqual(r['ticks'][-1],920)
            self.assertEqual(set(r),{'ticks','role','label'})
            self.assertTrue(all(b-a>=40 for a,b in zip(r['ticks'],r['ticks'][1:])))

    def test_history_selection_and_calibration_are_separate(self):
        from ..limits.history_panel import point
        p=dict(early=.1,late=.55,tail=.23,accept=True,calibration=False)
        q=dict(early=.2,late=.58,tail=.12,accept=False,calibration=True)
        self.assertEqual(point(.4,.6,[p,q],1,False),point(.4,.6,[p],1,False))
        self.assertAlmostEqual(point(.4,.6,[p,q],1,True)[2],.59)
        self.assertEqual(point(.56,.6,[p,q],1,False)[0],-1)
        self.assertEqual(point(.6,.4,[p,q],1,False)[2],0)
        p['early']=.8
        self.assertEqual(point(.4,.6,[p,q],4,False)[0],-5)

    def test_electrical_scopes_follow_path_length(self):
        from ..limits.labelled_reader import study_requests
        epochs=[dict(score=x) for x in (0.,.1,.2,.3)]
        for method in ('A','D'):
            key='synapse_ohms' if method=='A' else 'contact_ohms'
            for scope,rank in [(4,0),(2,0),(2,2),(1,1)]:
                ext=dict(mode='fixed',scope=scope,rank=rank)
                base,minus,plus,both,res=study_requests({},method,ext,epochs)
                for i in range(4):
                    loc=i if method=='A' else 3-i
                    active=rank<=loc<rank+scope
                    self.assertAlmostEqual(minus['receiver_scales'][i],.99 if active else 1.)
                    self.assertAlmostEqual(plus['receiver_scales'][i],1.01 if active else 1.)
                    self.assertAlmostEqual(res[key][i],85140000. if active else 86000000.)
                self.assertEqual(both,{**plus,**res})
                self.assertEqual(base,{})

    def test_joint_uses_winning_measured_geometry(self):
        from ..limits.labelled_reader import study_requests
        q=dict(unit_links=[12,10,7,2])
        ext=dict(mode='joint',scope=2,rank=0)
        epochs=[dict(score=x) for x in (0.,.2,.1,.15)]
        epochs[1].update(request=dict(q,receiver_scales=[.99,.99,1.,1.]),
                         observations=[dict(source=self.target,label=YES,early=.1,late=.5),
                                       dict(source=[20,170,340,520],label=NO,early=.2,late=.3,tail=.1)])
        proposals=study_requests(q,'A',ext,epochs)
        self.assertEqual(proposals[-1],dict(proposals[1],unit_links=[12,11,7,2]))
        self.assertEqual(q['unit_links'],[12,10,7,2])

    def test_explicit_cables_do_not_change_the_teaching_panel(self):
        from ..limits.labelled_reader import design
        rows=[dict(ticks=list(self.target),label=YES,role='train'),
              dict(ticks=[20,110,340,520],label=NO,role='train'),
              dict(ticks=[20,150,340,520],label=YES,role='calibration')]
        spec=dict(version=3,rule=TOLERANT,plastic=True,rows=rows)
        job=dict(baseline=1,method='D',target=[],calibration=spec)
        for mode in ('fork','soma'):
            request=dict(job,calibration=dict(spec,topology=mode))
            self.assertEqual(design(request),design(job))
            for change in (dict(method='A'),dict(baseline=2),dict(target=list(self.target))):
                with self.assertRaises(ValueError):
                    design(dict(request,**change))
        with self.assertRaises(ValueError):
            design(dict(job,calibration=dict(spec,topology='unknown')))

    def test_soma_join_halves_an_isolated_proximal_response(self):
        from ..limits.fork_probe import curve
        req=dict(site=13,length=85,tip=126,middle_contacts=1,middle_scale=1,
                 distal_scale=1,resistance=86e6)
        def signal(join,fork):
            return curve([20],req,13,join,fork,[1])
        chain=signal(1,False)
        self.assertGreater(max(chain),0.)
        self.assertEqual(signal(1,True),chain)
        self.assertEqual(signal(0,True),[x/2 for x in chain])

    def test_clipped_calibration_keeps_training_separate(self):
        from ..limits.edge_calibration import boundary_example, augment
        from ..limits.independent import expected
        from ..limits.labelled_reader import design
        self.assertEqual(boundary_example((20,251,316,520)), (20,246,286,520))
        self.assertIsNone(boundary_example(self.target))
        for arm in ('DT2','DT3'):
            name='L13'+arm
            spec=dict(name='L13', nodes={arm:11}, target=[20,70,476,520],
                      cal={'T':[[20,228,281,520],[20,65,472,520]]})
            before,_=design(expected(spec,arm))
            result=dict(augment({name:[spec,arm,dict(name=name)]},include_corner=True))
            job=expected(result[name][0],arm)
            rows,_=design(job)
            self.assertEqual(rows[:-2],before)
            self.assertEqual([(r['ticks'],r['label'],r['role']) for r in rows[-2:]],
                             [([20,440,480,520], NO,'calibration'),([20,80,480,520],YES,'calibration')])
            if arm=='DT3':
                self.assertEqual(job['target'],[])

    def test_primary_family_is_paired_and_adjusted(self):
        from ..limits.series_compare import adjust,exact,interval
        self.assertEqual(exact(0,0),1.)
        self.assertEqual(exact(7,1),exact(1,7))
        self.assertEqual(exact(7,1),18/256)
        p=[{'p':x} for x in [.02,.01,1.,.026]]
        adjust(p)
        self.assertEqual([x['holm'] for x in p],[.06,.04,1.,.06])
        self.assertFalse(interval([],1,'x'))
        self.assertGreater(interval([0]*20,1,'x')['upper'],0)

    def test_stream_units_are_recordings(self):
        from ..limits.series_compare import stream_limits
        fixed=dict(seconds=20,extra=1,extra_outside_grey=0)
        rows=[dict(fixed,actual=k,miss=int(k==1)) for k in (0,1,9)]
        miss,rate,outside=stream_limits(rows,'AT2','whole')
        self.assertEqual((miss['n'],miss['target_mean']),(2,.5))
        self.assertEqual((rate['n'],rate['target_mean']),(3,.05))
        self.assertEqual(outside['ci'],'cases only')

    def test_independent_inputs_and_leak_detection(self):
        from ..limits.independent import ARMS,expected,guard,identity
        t=list(self.target)
        far=[20,200,360,520]
        close=[20,143,342,520]
        spec=dict(target=t,cal=dict(E=[far],T=[far,close]),nodes=dict.fromkeys(ARMS,11))
        for arm in ARMS:
            job=expected(spec,arm)
            self.assertEqual(job['target'],[] if arm[2]=='3' else t)
            self.assertFalse(job['inputs'])
        # A shifted copy must be rejected before role and distance checks.
        bad=[[x+17 for x in close]]*16
        self.assertEqual(identity(bad[0]),tuple(close))
        with self.assertRaisesRegex(ValueError,'control leak'):
            guard(spec,{'near':bad},set(),set())

    def test_grid_verifier_preserves_a_measured_miss(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from ..limits.grid_probe import confirm
        with TemporaryDirectory() as td:
            folder=Path(td)
            (folder/'Signals').mkdir()
            with (folder/'Signals/trace.csv').open('w') as f:
                f.write('model_time,Model.DatasetMatrix.Generator1.Output,Model.Neuron.Output,'
                        'Model.Neuron.LTZone.OutputPotential,Model.Follower.Dendrite1_1.ExcSynapse1.OutInCopy\n')
                for i in range(1600):
                    pulse=int(any(t<=i<t+20 for t in self.target))
                    f.write(f'{i/20000},{pulse},0,0.01,0\n')
            row=dict(ticks=self.target,early=.01,late=.01,tail=.01,first='silent',label=YES)
            self.assertEqual(confirm(folder,row,False),([],0.))
            with self.assertRaisesRegex(ValueError,'threshold decision'):
                confirm(folder,dict(row,first='hit'),False)
            with self.assertRaisesRegex(ValueError,'predicted extrema'):
                confirm(folder,dict(row,late=.02),False)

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
