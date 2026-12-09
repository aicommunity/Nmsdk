"""Targeted actual03 actor and strictly attested waiting-console cases."""
import copy
from pathlib import Path
import sys
import unittest
import p7_host_control_operations as o


def valid_inputs():
    identity=dict(pid=o.OLD_PID,creation_filetime=o.OLD_FT,job_name=o.OLD_JOB,executable=str(Path(sys.executable)))
    console=dict(pid=o.OLD_CONSOLE['pid'],running=True,
                 identity={k:o.OLD_CONSOLE[k] for k in ('executable','creation_filetime')},
                 executable_record=dict(path=o.OLD_CONSOLE['executable'],bytes=o.OLD_CONSOLE['bytes'],sha256=o.OLD_CONSOLE['sha256']))
    return [identity,{k:identity[k] for k in ('executable','creation_filetime')},o.OLD_JOB,
            [o.OLD_PID,o.OLD_CONSOLE['pid']],dict(phase='waiting_for_observed_host_use',native_started=False,active_processes=[]),
            dict(memory_bytes=26*o.GIB,maximum_processes=64),console]


class WaitingConsoleTests(unittest.TestCase):
    def test_only_the_exact_console_birth_image_and_kernel_roster_are_accepted(self):
        args=valid_inputs();o.waiting_identity_valid(*args)
        variants=[]
        a=copy.deepcopy(args);a[6]['identity']['creation_filetime']=str(int(o.OLD_CONSOLE['creation_filetime'])+1);variants.append(a)
        a=copy.deepcopy(args);a[6]['executable_record']['sha256']='0'*64;variants.append(a)
        a=copy.deepcopy(args);a[6]['identity']['executable']=r'C:\Projects\foreign\conhost.exe';variants.append(a)
        a=copy.deepcopy(args);a[3].append(123456);variants.append(a)
        a=copy.deepcopy(args);a[1]['creation_filetime']=str(int(o.OLD_FT)+1);variants.append(a)
        a=copy.deepcopy(args);a[2]+='-foreign';variants.append(a)
        a=copy.deepcopy(args);a[4]['native_started']=True;variants.append(a)
        for index,a in enumerate(variants):
            with self.subTest(index=index),self.assertRaises(ValueError):o.waiting_identity_valid(*a)

    def test_actual_retained_wait_is_observed_without_stop_or_admission(self):
        p,binding=o.source_binding()
        proof=p.small_json(o.DATA/'Reviews/p7-host-control456-preflight-02/verification.json')
        evidence=o.inspect_waiting(p,proof['plan'],callback=None)
        self.assertEqual(evidence['attested_private_console']['pid'],o.OLD_CONSOLE['pid'])
        self.assertEqual(set(evidence['kernel_members']),{o.OLD_PID,o.OLD_CONSOLE['pid']})
        self.assertTrue(evidence['actual_retained_process_and_job_handles'])
        self.assertFalse(evidence['progress']['native_started'])

    def test_new03_actual_owned_entry_is_bound_and_wrong_role_is_rejected(self):
        p,binding=o.source_binding()
        from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
        folder=o.locations('preflight')[2]/'actual-actor-source-probe'
        with OwnedWorker(python=sys.executable,entry=o.OWN/o.ACTORS['controller'],arguments=['--source-role-probe'],
                         output=folder,memory_bytes=22*o.GIB,maximum_processes=64,maximum_wall_seconds=216000) as job:
            result=job.wait()
        self.assertTrue(o.natural(result));reader=o.actual_reader(p,binding)
        self.assertEqual(reader.owned(folder,o.SCRIPTS/'run_robustness_control_controller.py',22*o.GIB,64,216000)[0],result)
        with self.assertRaises(ValueError):
            reader.owned(folder,o.SCRIPTS/'run_robustness_control_slot.py',22*o.GIB,64,216000)
