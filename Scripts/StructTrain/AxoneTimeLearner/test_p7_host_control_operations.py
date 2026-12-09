"""New operational boundaries only; accepted455 seven cases are retained."""
import copy
from pathlib import Path
import sys
import unittest

import p7_host_control_operations as o


class HostOperationalTests(unittest.TestCase):
    def test_actual_controller_entry_has_real_owned_capture_and_reader_validation(self):
        p,binding=o.source_binding()
        from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
        folder=o.locations('preflight')[2]/'actual-actor-source-probe'
        with OwnedWorker(python=sys.executable,entry=o.OWN/o.ACTORS['controller'],
            arguments=['--source-role-probe'],output=folder,memory_bytes=22*o.GIB,
            maximum_processes=64,maximum_wall_seconds=216000) as job:
            result=job.wait()
        self.assertTrue(o.natural(result))
        reader=o.actual_reader(p,binding)
        observed,identity,request=reader.owned(folder,o.SCRIPTS/'run_robustness_control_controller.py',22*o.GIB,64,216000)
        self.assertEqual(observed,result)
        self.assertEqual(request['entry']['path'],str(o.OWN/o.ACTORS['controller']))
        self.assertEqual(request['arguments'],['--source-role-probe'])
        for memory,processes,wall in ((21*o.GIB,64,216000),(22*o.GIB,96,216000),(22*o.GIB,64,216001)):
            with self.subTest(memory=memory,processes=processes,wall=wall),self.assertRaises(ValueError):
                reader.owned(folder,o.SCRIPTS/'run_robustness_control_controller.py',memory,processes,wall)
        with self.assertRaises(ValueError):
            reader.owned(folder,o.SCRIPTS/'run_robustness_control_slot.py',22*o.GIB,64,216000)

    def test_source_roles_round_trip_and_keep_original_numeric_scope(self):
        import json
        p,binding=o.source_binding()
        self.assertEqual(binding,json.loads(json.dumps(binding)))
        base=o.base_preflight(p);plan=o.plan_for(binding,base)
        self.assertEqual(plan['control_counts'],dict(serial=1,parallel=10,scientific_primary_replicates=0))
        for phase in ('control','aggregate'):
            self.assertEqual(plan['commands'][phase]['arguments'],base['base_plan']['commands'][phase]['arguments'])
            self.assertEqual(plan['commands'][phase]['memory_bytes'],base['base_plan']['commands'][phase]['memory_bytes'])
            self.assertNotEqual(plan['commands'][phase]['entry'],base['base_plan']['commands'][phase]['entry'])
        self.assertEqual(binding['compiled_execution_root'],p.ROOT)
        self.assertFalse(binding['scientific_P7_admitted'])

    def test_wrong_pid_birth_job_or_descendant_cannot_authorize_waiting_job_stop(self):
        identity=dict(pid=o.OLD_PID,creation_filetime=o.OLD_FT,job_name=o.OLD_JOB,executable=str(Path(sys.executable)))
        current={k:identity[k] for k in ('executable','creation_filetime')}
        progress=dict(phase='waiting_for_observed_host_use',native_started=False,active_processes=[])
        limits=dict(memory_bytes=26*o.GIB,maximum_processes=64)
        args=[identity,current,o.OLD_JOB,[o.OLD_PID],progress,limits]
        o.waiting_identity_valid(*args)
        variants=[]
        a=copy.deepcopy(args);a[1]['creation_filetime']=str(int(o.OLD_FT)+1);variants.append(a)
        a=copy.deepcopy(args);a[2]=o.OLD_JOB+'-foreign';variants.append(a)
        a=copy.deepcopy(args);a[3].append(123456);variants.append(a)
        a=copy.deepcopy(args);a[4]['native_started']=True;variants.append(a)
        a=copy.deepcopy(args);a[4]['phase']='running';variants.append(a)
        a=copy.deepcopy(args);a[5]['maximum_processes']=96;variants.append(a)
        for index,a in enumerate(variants):
            with self.subTest(index=index),self.assertRaises(ValueError):o.waiting_identity_valid(*a)

    def test_fresh_admission_uses_actual_resource_reader_and_preserves_base(self):
        p,binding=o.source_binding()
        admission=o.resource_admission(p,binding)
        self.assertIs(admission.aggregate,sys.modules['robustness_control_aggregate'])
        self.assertEqual(Path(admission.__file__),p.SCRIPTS/p.BASE['admission'][0])
        self.assertEqual(admission.__axone_host_profile__['ast_changes'],[])
        expected=o.OWN/o.ACTORS['reader']
        self.assertEqual(o.actual_entry(o.SCRIPTS/'Analyze-Server15RobustnessControlAggregate.py',2*o.GIB,8,3600),expected)
        with self.assertRaises(ValueError):
            o.actual_entry(o.SCRIPTS/'Analyze-Server15RobustnessControlAggregate.py',2*o.GIB,8,3601)


if __name__=='__main__':unittest.main()
