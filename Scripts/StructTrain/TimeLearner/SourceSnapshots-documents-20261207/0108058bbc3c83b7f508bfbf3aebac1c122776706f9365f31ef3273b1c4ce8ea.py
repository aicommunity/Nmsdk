"""Portable campaign controls and full declaration on a real frozen model."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from ..frozen_cadence_campaign import (CADENCE_PHASES, commit_declaration,
                                        declarations, validate_request)
from ..model_identity import canonical_model_sha256
from ..native_evidence import EvidenceError, load


class FrozenCadenceControls(unittest.TestCase):
    def request(self):
        row = dict(kind='timelearner_frozen_cadence_campaign', schema_version=1,
            job_id='branch-cadence-check',execution_root='/worker',output_root='/worker/readbacks',
            output_registry=None,tool_commit='a'*40,sdk_source='/sdk',model_revision='b'*64,
            threshold=.07,original_training_outcome='unknown_after_external_timeout',
            execution_phases=list(CADENCE_PHASES),minimum_controller_free_bytes=32*1024**3,
            minimum_output_free_bytes=32*1024**3,maximum_output_bytes=12*1024**3,
            maximum_phase_output_bytes=768*1024**2,controller_disk_bytes=64*1024**2,
            maximum_wait_seconds=600,maximum_campaign_seconds=300000,
            native_wall_seconds={p:7200 for p in CADENCE_PHASES})
        row.update({k:dict(path='/source/'+k+'.json',size=100,sha256='c'*64)
                    for k in ('runtime','model','source_manifest','source_catalogue')})
        return row

    def test_request_rejects_lost_source_binding_and_duplicate_phases(self):
        self.assertEqual(validate_request(self.request()),self.request())
        for mutation in ('source','duplicate','wall','nan','scope'):
            q=self.request()
            if mutation=='source':q['source_manifest'].pop('sha256')
            elif mutation=='duplicate':q['execution_phases'].append(q['execution_phases'][0])
            elif mutation=='wall':q['native_wall_seconds'].pop(CADENCE_PHASES[0])
            elif mutation=='nan':q['threshold']=float('nan')
            else:q['maximum_phase_output_bytes']=q['maximum_output_bytes']+1
            with self.subTest(mutation=mutation),self.assertRaises(EvidenceError):
                validate_request(q)

    def test_all_conditions_are_in_private_git_before_native_and_cannot_be_overwritten(self):
        with tempfile.TemporaryDirectory() as temporary:
            controls=Path(temporary).resolve()
            subprocess.run(['git','init','-q',str(controls)],check=True,capture_output=True)
            (controls/'.gitattributes').write_bytes(b'* -text\n')
            (controls/'request.json').write_bytes(b'{"kind":"declared-input"}\n')
            subprocess.run(['git','-C',str(controls),'add','.'],check=True,capture_output=True)
            subprocess.run(['git','-C',str(controls),'-c','user.name=Test','-c','user.email=test@local',
                'commit','-qm','Initial input'],check=True,capture_output=True)
            declared=dict(all_conditions={p:dict(position=i%8) for i,p in enumerate(CADENCE_PHASES)})
            binding=commit_declaration(controls,declared)
            self.assertTrue(binding['before_first_native_call'])
            raw=subprocess.check_output(['git','-C',str(controls),'show',
                binding['commit']+':declared-conditions.json'])
            self.assertEqual(raw,(controls/'declared-conditions.json').read_bytes())
            self.assertEqual(load(controls/'declared-conditions.json'),declared)
            self.assertNotEqual(binding['commit'],binding['parent_commit'])
            with self.assertRaises((EvidenceError,FileExistsError)):
                commit_declaration(controls,declared)


class ActualFrozenCadenceCampaign(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        job=os.environ.get('TIMELEARNER_CADENCE_JOB')
        runtime=os.environ.get('TIMELEARNER_CADENCE_RUNTIME')
        if os.name!='posix' or not job or not runtime:
            raise unittest.SkipTest('requires the real frozen job and compiled runtime')
        cls.original=load(Path(job));cls.runtime=load(Path(runtime))

    def test_all_32_bound_cases_cover_positions_cadences_and_reset_without_changing_model(self):
        before=canonical_model_sha256(self.original)
        rows=declarations(self.original,self.runtime,'new-campaign-attempt')
        self.assertEqual(set(rows),set(CADENCE_PHASES))
        groups={}
        for row in rows.values():
            design=row['design']
            groups.setdefault((design['cadence'],design['following_trial_reset_policy']),set()).add(
                design['target_position'])
            self.assertEqual(design['first_trial_reset_policy'],'reset_per_trial')
            self.assertGreaterEqual(design['final_quiet_tail_minimum_seconds'],2)
            self.assertFalse(design['training_performed'])
            self.assertFalse(design['threshold_selected'])
            self.assertIsNone(design['expected_response_counts'])
        self.assertEqual(len(groups),4)
        self.assertTrue(all(positions==set(range(8)) for positions in groups.values()))
        self.assertEqual(len({r['binding']['condition_fingerprint']for r in rows.values()}),32)
        self.assertEqual(canonical_model_sha256(self.original),before)


if __name__=='__main__':unittest.main()
