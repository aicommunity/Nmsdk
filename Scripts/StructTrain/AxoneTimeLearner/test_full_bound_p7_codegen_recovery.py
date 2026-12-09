"""Fault controls from the exact declared negative metadata; no Native replay."""
import copy
import hashlib
import json
import os
from pathlib import Path
import unittest

import full_bound_p7_codegen_recovery as subject
import full_bound_p7_repaired_artifacts as strict


def bound(ref):
    raw=Path(ref['path']).read_bytes()
    assert len(raw)<=1024**2 and len(raw)==ref['bytes'] and hashlib.sha256(raw).hexdigest()==ref['sha256']
    return json.loads(raw)


def fixture():
    policy=json.loads(Path(os.environ['AXONE_P7_RECOVERY_POLICY']).read_bytes())
    subject.references(policy)
    values={name:bound(policy[key]) for name,key in (
        ('owner','negative_owner'),('proof','negative_proof'),('identity','worker_identity'),('timeout','timeout'),('lifecycle','lifecycle'))}
    values.update({name:bound(policy['closed_build_records'][file]) for name,file in
        (('compiled','compile-result.json'),('linked','link-result.json'),('listing','linked-inventory.json'))})
    return policy,values


class RetainedP7Codegen(unittest.TestCase):
    def test_exact_origin_remains_negative_and_strict_guard_refuses_it(self):
        policy,values=fixture();before=copy.deepcopy(values);result=subject.origin(**values)
        self.assertFalse(result['original_build_owner_complete']);self.assertFalse(result['original_build_natural_closure'])
        self.assertEqual(values,before)
        with self.assertRaises(ValueError):
            strict.closed_build(policy['negative_owner'],policy['worker_identity'],bound)

    def test_unknown_or_additional_helper_is_refused(self):
        for mode in ('image','extra','query'):
            unused,values=fixture();timeout=values['timeout']
            if mode=='image':timeout['last_nonconsole_auxiliaries'][0]['executable']=r'C:\foreign.exe'
            elif mode=='extra':timeout['last_nonconsole_auxiliaries'].append(dict(subject.HELPER,pid=99))
            else:timeout['identity_query_errors'].append(dict(pid=99))
            with self.subTest(mode=mode),self.assertRaises(ValueError):subject.origin(**values)

    def test_different_worker_or_helper_creation_is_refused(self):
        for mode in ('worker','helper','job'):
            unused,values=fixture()
            if mode=='worker':values['identity']['creation_filetime']='1'
            elif mode=='helper':values['timeout']['observed_nonconsole_auxiliary_identities'][0]['creation_filetime']='1'
            else:values['owner']['owned_job']['job_name']='foreign'
            with self.subTest(mode=mode),self.assertRaises(ValueError):subject.origin(**values)

    def test_live_unknown_or_different_terminal_scope_is_refused(self):
        for key,value in (('all_processes_closed',False),('execution','running'),('returncode',0),('descendants_at_main_exit',[99])):
            unused,values=fixture();values['owner']['owned_job'][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):subject.origin(**values)

    def test_compiler_and_linker_must_have_actual_zero_integer_status(self):
        for key in ('compiled','linked'):
            for value in (1,False,None):
                unused,values=fixture();values[key]['returncode']=value
                with self.subTest(key=key,value=value),self.assertRaises(ValueError):subject.origin(**values)

    def test_reduced_listing_or_model_bodies_are_refused(self):
        for key,value in (('scientific_cases',54),('total_cases',55),('test_bodies_executed',True),('scientific_P7_admitted',True)):
            unused,values=fixture();values['listing'][key]=value
            with self.subTest(key=key),self.assertRaises(ValueError):subject.origin(**values)

    def test_operation_failure_or_different_wait_error_is_refused(self):
        for mode in ('operation','unknown','proof'):
            unused,values=fixture()
            if mode=='operation':values['lifecycle']['operation_error']=dict(type='RuntimeError',message='link failed')
            elif mode=='unknown':values['lifecycle']['observation_error']['message']='unknown'
            else:values['proof']['error']='other failure'
            with self.subTest(mode=mode),self.assertRaises(ValueError):subject.origin(**values)

    def test_positive_relabelling_and_different_origin_bytes_are_refused(self):
        for mode in ('owner','proof','hash'):
            policy,values=fixture()
            with self.subTest(mode=mode),self.assertRaises(ValueError):
                if mode=='hash':
                    policy['negative_owner']['sha256']='f'*64;subject.references(policy)
                else:
                    values[mode]['complete']=True;subject.origin(**values)


if __name__=='__main__':unittest.main()
