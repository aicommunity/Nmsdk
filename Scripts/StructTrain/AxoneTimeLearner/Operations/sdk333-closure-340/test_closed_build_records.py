"""Tamper the retained, closed build evidence; never invoke compiler or Native."""
import copy
import os
from pathlib import Path
import unittest
import closed_build_records as audit


class ClosedBuildEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        inputs=audit.read(os.environ['AXONE_SDK340_INPUTS'])
        cls.records={key:audit.read(path) for key,path in inputs['paths'].items()}
        cls.required,cls.selected=inputs['required'],inputs['selected']
        cls.ids=audit.linked_ids(Path(inputs['inventory']).read_bytes())
        cls.source=inputs['actual_source']

    def setUp(self):
        self.r=copy.deepcopy(self.records)

    def reject(self,reason,**changes):
        args=dict(records=self.r,required=self.required,selected=self.selected,ids=self.ids,actual_source=self.source)
        args.update(changes)
        with self.assertRaisesRegex(ValueError,reason):
            audit.validate(**args)

    def test_retained_compile_is_not_a_scientific_or_auxiliary_exit_attestation(self):
        result=audit.validate(self.r,self.required,self.selected,self.ids,self.source)
        self.assertTrue(result['compile_link_deploy_attested'])
        self.assertFalse(result['scientific_execution_attested'])
        self.assertFalse(result['individual_auxiliary_same_handle_exit_attested'])
        self.assertFalse(result['runtime_artifact_admission_complete'])

    def test_original_negative_owner_cannot_be_relabelled(self):
        self.r['owner']['complete']=True;self.reject('original_negative_owner_required')

    def test_different_owner_failure_is_rejected(self):
        self.r['owner']['error']='other';self.reject('unexpected_owner_failure')

    def test_incomplete_controller_is_rejected(self):
        self.r['controller']['complete']=False;self.reject('build_controller')

    def test_old_344_inventory_is_rejected(self):
        self.r['controller']['required_linked_inventory']=344;self.reject('build_controller')

    def test_changed_mirrored_evidence_is_rejected(self):
        self.r['owner']['build_owned_job']['returncode']=1;self.reject('owner_evidence_disagrees')

    def test_force_closed_job_cannot_be_accepted(self):
        self.r['job']['descendants_terminated']=True
        self.r['owner']['build_owned_job']=copy.deepcopy(self.r['job'])
        self.reject('whole_job_not_natural_closed')

    def test_still_live_job_cannot_be_accepted(self):
        self.r['job']['all_processes_closed']=False
        self.r['owner']['build_owned_job']=copy.deepcopy(self.r['job'])
        self.reject('whole_job_not_natural_closed')

    def test_reused_syntax_pid_is_rejected(self):
        self.r['identity']['creation_filetime']='134411263109649826';self.reject('actual_build_identity')

    def test_new_limits_cannot_be_substituted(self):
        self.r['request']['maximum_wall_seconds']=43200;self.reject('original_limits')

    def test_arbitrary_observer_error_is_rejected(self):
        self.r['observer']['error']='other'
        self.r['owner']['auxiliary_observer']=copy.deepcopy(self.r['observer'])
        self.reject('unexpected_observer_failure')

    def test_invented_individual_exit_time_is_rejected(self):
        self.r['observer']['auxiliaries'][0]['same_handle_exit_times']={'exit_filetime':'1'}
        self.r['owner']['auxiliary_observer']=copy.deepcopy(self.r['observer'])
        self.reject('auxiliary_unknowns_changed')

    def test_failed_build_commands_are_rejected(self):
        self.r['built']['build_exit']=1;self.reject('actual_build_commands_failed')

    def test_missing_targeted_linked_condition_is_rejected(self):
        self.reject('linked_inventory_incomplete',ids=self.ids-{self.selected[-1]})

    def test_changed_source_is_rejected(self):
        source=copy.deepcopy(self.source);source['root']['status']=' M file'
        self.reject('source_changed',actual_source=source)

    def test_duplicate_linked_inventory_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'duplicate_linked_id'):
            audit.linked_ids(b'Suite.\n  Case\n  Case\n')


if __name__=='__main__':
    unittest.main()
