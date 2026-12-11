import json,hashlib,tempfile,unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from ..dendr_technical_train_retry import binding
from ..native_evidence import EvidenceError

class TechnicalTrainRetryTest(unittest.TestCase):
    def fixture(self):
        original=dict(kind='dendr_timelearner2_condition_Train',condition_id='declared',job_id='old',
            conditional_frequency_control=False,files={n:n for n in ('condition.json','corpus.json','kernel.json','receiver-archive.json')})
        q=dict(original,schema_version=4,job_id='new',technical_retry=True,technical_repeat=True,resource_pilot=False)
        q['files']=dict(original['files'])
        a=dict(kind='dendr_timelearner2_technical_Train_repeat_authorization',schema_version=1,slot=6,global_limit=8,
            maximum_additional_scientific_Trains=1,condition_id='declared',replacement_job='new',previous_job='old',original_request_sha256='abc')
        audit=dict(execution='completed',validity='valid',native_model_calls=0,original_job='old',original_request_sha256='abc',
            complete_scientific_result_recoverable_without_Train=False,source_files_unchanged=True,source_files_deleted=0,
            original_process=dict(execution='process_error',all_processes_closed=True),
            publication=dict(packing=dict(verification=dict(all_original_bytes_verified=True)),restoration=dict(source_archive_modified=False)))
        return q,original,audit,a
    def test_exact_closed_unrecoverable_failure_is_admitted(self):
        values=self.fixture();self.assertIs(binding(*values),values[-1])
    def test_success_or_unclosed_process_is_not_retryable(self):
        for field,value in [('execution','completed'),('all_processes_closed',False)]:
            q,o,r,a=self.fixture();r['original_process'][field]=value
            with self.assertRaises(EvidenceError):binding(q,o,r,a)
    def test_recoverable_or_unverified_data_is_not_retryable(self):
        for field,value in [('complete_scientific_result_recoverable_without_Train',True),('source_files_unchanged',False),('source_files_deleted',1)]:
            q,o,r,a=self.fixture();r[field]=value
            with self.assertRaises(EvidenceError):binding(q,o,r,a)
    def test_slot_outside_global_budget_is_refused(self):
        for value in (0,9,True):
            q,o,r,a=self.fixture();a['slot']=value
            with self.assertRaises(EvidenceError):binding(q,o,r,a)
    def test_changed_physical_inputs_are_refused(self):
        for name in self.fixture()[0]['files']:
            q,o,r,a=self.fixture();q['files'][name]='changed'
            with self.assertRaises(EvidenceError):binding(q,o,r,a)
    def test_wrong_condition_predecessor_and_frequency_promotion_are_refused(self):
        for field,value in [('condition_id','other'),('job_id','old'),('conditional_frequency_control',True),('technical_retry',False)]:
            q,o,r,a=self.fixture();q[field]=value
            with self.assertRaises(EvidenceError):binding(q,o,r,a)

    def test_consumed_global_slot_cannot_be_reused(self):
        from ..dendr_technical_train_retry import consume
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);folder=root/'runs/study-control/technical-repeats';folder.mkdir(parents=True)
            for n in range(1,6):(folder/(str(n).zfill(3)+'.json')).write_text('{}')
            a=dict(slot=6,prior_consumed_slots=list(range(1,6)))
            context=SimpleNamespace(checked=lambda:root);q=dict(technical_repeat_authorization={'test':'only'})
            with patch('Scripts.StructTrain.TimeLearner.dendr_technical_train_retry.validate',return_value=a):
                consume(root,q,context);before=(folder/'006.json').read_bytes()
                with self.assertRaises(EvidenceError):consume(root,q,context)
            self.assertEqual((folder/'006.json').read_bytes(),before)

    def test_ledger_keeps_failure_and_selects_only_its_authorized_successor(self):
        from ..dendr_condition_ledger import select_attempts
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);context=SimpleNamespace(checked=lambda:root)
            descriptors=[]
            for job,retry in [('old',False),('new',True)]:
                folder=root/'incoming'/job;folder.mkdir(parents=True)
                raw=json.dumps(dict(technical_retry=retry)).encode();(folder/'request.json').write_bytes(raw)
                descriptors.append(dict(job_id=job,state='failed' if job=='old' else 'known',
                    request_sha256=hashlib.sha256(raw).hexdigest(),failure={'recorded':True}))
            with patch('Scripts.StructTrain.TimeLearner.dendr_technical_train_retry.validate',return_value={'previous_job':'old'}):
                for order in (descriptors,list(reversed(descriptors))):
                    selected,history=select_attempts(context,order)
                    self.assertEqual(selected['job_id'],'new');self.assertEqual(history[0]['job_id'],'old')
                descriptors[0]['state']='complete'
                with self.assertRaises(EvidenceError):select_attempts(context,descriptors)
