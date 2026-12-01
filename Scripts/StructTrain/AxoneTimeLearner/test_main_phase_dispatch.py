"""Metadata fixtures only: cannot publish a scientific phase or execute a model."""
from __future__ import annotations

from copy import deepcopy
import json
import os
from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parent))
import main_canonical_phase as phase


class PhaseFixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        base=Path(os.environ['AXONE_MAIN_EXECUTION_TEST_ROOT']).resolve(strict=True)
        if not base.is_relative_to(Path(r'C:\Projects\nmsdk-axone-control').resolve(strict=True)):raise RuntimeError('phase_fixture_root')
        cls.temporary=tempfile.TemporaryDirectory(prefix='phase-fixture-',dir=base);cls.source=Path(cls.temporary.name).resolve(strict=True)
        if not cls.source.is_relative_to(base):raise RuntimeError('phase_fixture_escape')
        cls.real=Path(os.environ['AXONE_MAIN_PHASE_SOURCE_ROOT']).resolve(strict=True);configurations={}
        def write(name,value):
            path=cls.source/name;path.parent.mkdir(parents=True,exist_ok=True)
            path.write_text(json.dumps(value)+'\n',encoding='utf-8');return {'workspace_path':name,**phase.lf_record(path)}
        for case in sorted(phase.all_ids()):
            name=phase.h.BASE+'P4/main-matrix-inputs-v1/'+case+'.json';condition=phase.h.read(cls.real/name)
            record=write(name,condition)
            configurations[case]=write('unit-only-configs/'+case+'.json',{'id':case,'source_condition_record':record})
        cls.index={'kind':'axone_main_training_index','runtime_execution_allowed':True,'protocol_id':'P4-main-axone-training-v3',
            'configurations':configurations};write(phase.INDEX,cls.index)
        cls.rows=[{'case_id':case,'native_pointer':{'sha256':phase.h.sha(('unit-native-'+case).encode())},
            'analysis_pointer':{'sha256':phase.h.sha(('unit-analysis-'+case).encode())},
            'training_complete':False,'state':'OutsideTolerance','presentations':8} for case in sorted(phase.canonical_ids())]

    @classmethod
    def tearDownClass(cls):cls.temporary.cleanup()

    def test_exact_planned_inventory_and_all_negative_outcomes_remain_eligible(self):
        self.assertEqual(len(phase.all_ids()),260);self.assertEqual(len(phase.canonical_ids()),60)
        result=phase.summary(self.rows);self.assertEqual(result['training_not_exact'],60);self.assertFalse(result['success_required_to_proceed'])

    def test_every_case_is_bound_to_its_real_declared_initial_state(self):
        for case in phase.all_ids():phase.checked_configuration(self.source,self.index,case)

    def test_missing_and_duplicate_canonical_cases_are_rejected(self):
        for rows in (self.rows[:-1],self.rows[:-1]+[self.rows[0]]):
            with self.assertRaisesRegex(RuntimeError,'all_sixty_unique'):phase.summary(rows)

    def test_reused_native_or_analysis_is_rejected(self):
        for key in ('native_pointer','analysis_pointer'):
            rows=deepcopy(self.rows);rows[1][key]=rows[0][key]
            with self.assertRaisesRegex(RuntimeError,'reused_parent'):phase.summary(rows)

    def test_false_exact_unknown_state_and_excess_presentations_are_rejected(self):
        for change in ({'training_complete':True},{'state':'Unreviewed'},{'presentations':99999}):
            rows=deepcopy(self.rows);rows[0].update(change)
            with self.assertRaisesRegex(RuntimeError,'invalid_outcome'):phase.summary(rows)

    def test_canonical_case_does_not_need_a_fabricated_phase(self):
        case=next(iter(phase.canonical_ids()))
        with patch.object(phase,'admit',side_effect=AssertionError('unexpected_phase_admission')):
            self.assertIsNone(phase.require_phase(self.source,'a'*40,self.source,case,None,None))

    def test_heterogeneous_missing_phase_stops_before_admission(self):
        case=next(iter(phase.all_ids()-phase.canonical_ids()))
        with patch.object(phase,'admit',side_effect=AssertionError('unexpected_phase_admission')):
            with self.assertRaisesRegex(RuntimeError,'requires_real_canonical_phase'):
                phase.require_phase(self.source,'a'*40,self.source,case,None,None)

    def test_legacy_canonical_entry_cannot_start_a_heterogeneous_case(self):
        case=next(iter(phase.all_ids()-phase.canonical_ids()))
        with patch.object(phase,'admit',side_effect=AssertionError('unexpected_phase_admission')):
            with self.assertRaisesRegex(RuntimeError,'canonical_executor_does_not_start'):
                phase.require_phase(self.source,'a'*40,self.source,case,self.source/'not-a-phase',None,canonical_only=True)

    def test_heterogeneous_case_calls_real_admission_instead_of_trusting_a_path(self):
        case=next(iter(phase.all_ids()-phase.canonical_ids()))
        with patch.object(phase,'admit',side_effect=RuntimeError('actual_sealed_phase_required')) as check:
            with self.assertRaisesRegex(RuntimeError,'actual_sealed_phase_required'):
                phase.require_phase(self.source,'a'*40,self.source,case,self.source/'not-a-phase',None)
            self.assertEqual(check.call_count,1)

    def test_cannot_collect_a_positive_phase_from_an_incomplete_list(self):
        with patch.object(phase.h,'verified_pointer',side_effect=AssertionError('parent_admission_should_not_run')):
            with self.assertRaisesRegex(RuntimeError,'sixty_analyses_required'):
                phase.collect(self.source,'a'*40,self.source,[],None,self.source/'no-phase-created')
        self.assertFalse((self.source/'no-phase-created').exists())


if __name__=='__main__':unittest.main(verbosity=2)
