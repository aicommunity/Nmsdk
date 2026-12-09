"""Actual source-view projection, adversarial changes and actual05 entry."""
import ast
import copy
import sys
import unittest
import p7_host_control_operations as o
import p7_execution_read_view as projected

ACTUAL_BASE_CONTEXT=None
ACTUAL_BINDING=None


class ExecutionReadViewTests(unittest.TestCase):
    def test_only_three_source_locations_change_and_runtime_content_identity_stays_equal(self):
        p,binding=o.source_binding();self.assertEqual(binding,ACTUAL_BINDING)
        current=o.actual_context(p,binding,ACTUAL_BASE_CONTEXT)
        self.assertEqual(current['source_root'],str(o.VIEW))
        normalized=copy.deepcopy(current);normalized['source_root']=ACTUAL_BASE_CONTEXT['source_root']
        for key in ('windows_backend','supervisor'):normalized[key]['path']=ACTUAL_BASE_CONTEXT[key]['path']
        self.assertEqual(normalized,ACTUAL_BASE_CONTEXT)
        import p7_recovered_control_runtime_bridge as bridge
        directory=str(o.DATA/'Runtime/p7wc-4683d09e-a12404e3f9ce-s0-01')
        before=bridge.prospective_gate(ACTUAL_BASE_CONTEXT,directory,loader_environment=ACTUAL_BASE_CONTEXT['artifact_loader_environment'])
        after=bridge.prospective_gate(current,directory,loader_environment=current['artifact_loader_environment'])
        self.assertEqual(before['runtime_fingerprint'],after['runtime_fingerprint'])

    def test_changed_heads_code_or_compile_claim_cannot_borrow_the_view(self):
        p,binding=o.source_binding();view=p.small_json(binding['execution_read_view']['admission']['path'])
        from Scripts.StructTrain.TimeLearner.runtime import source_closure
        kwargs=dict(current_closure=source_closure(o.VIEW),
            backend_record=p.record(o.VIEW/'Scripts/StructTrain/TimeLearner/windows_process.py'),
            supervisor_record=p.record(o.VIEW/'Scripts/StructTrain/AxoneTimeLearner/Run-Server15NativeGate.py'))
        bad=copy.deepcopy(view);bad['original_executable_recompiled']=True
        with self.assertRaises(ValueError):projected.project_context(ACTUAL_BASE_CONTEXT,bad,**kwargs)
        bad=copy.deepcopy(view);bad['read_view_source_closure']['Bin']['head']='0'*40
        with self.assertRaises(ValueError):projected.project_context(ACTUAL_BASE_CONTEXT,bad,**kwargs)
        bad_args=copy.deepcopy(kwargs);bad_args['backend_record']['sha256']='0'*64
        with self.assertRaises(ValueError):projected.project_context(ACTUAL_BASE_CONTEXT,view,**bad_args)
        tree,_=p.transformed('admission',(o.SCRIPTS/'robustness_group_admission.py').read_bytes())
        changed=projected.source_view_admission_tree(tree,o.VIEW)
        compile(changed,'read-view-qualified-admission','exec')
        self.assertEqual(sum(isinstance(n,ast.Name) and n.id=='ACTUAL_READ_VIEW_ROOT' for n in ast.walk(changed)),1)

    def test_actual05_actor_record_matches_the_real_source_view_reader(self):
        p,binding=o.source_binding()
        from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
        folder=o.locations('preflight')[2]/'actual-actor-source-probe'
        with OwnedWorker(python=sys.executable,entry=o.OWN/o.ACTORS['controller'],arguments=['--source-role-probe'],
                         output=folder,memory_bytes=22*o.GIB,maximum_processes=64,maximum_wall_seconds=216000) as job:
            result=job.wait()
        self.assertTrue(o.natural(result));reader=o.actual_reader(p,binding)
        source=o.VIEW/'Scripts/StructTrain/AxoneTimeLearner/run_robustness_control_controller.py'
        self.assertEqual(reader.owned(folder,source,22*o.GIB,64,216000)[0],result)
        admission=o.resource_admission(p,binding)
        self.assertEqual(admission.ACTUAL_READ_VIEW_ROOT,o.VIEW)
        with self.assertRaises(ValueError):
            reader.owned(folder,o.VIEW/'Scripts/StructTrain/AxoneTimeLearner/run_robustness_control_slot.py',22*o.GIB,64,216000)
