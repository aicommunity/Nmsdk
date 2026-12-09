"""One changed04 actor/history boundary; previous4+3 cases are retained."""
import os
import sys
import unittest
import p7_host_control_operations as o


class HistoryEntryTests(unittest.TestCase):
    def test_actual04_entry_inherits_verified_history_and_keeps_real_owned_binding(self):
        p,binding=o.source_binding();history=binding['git_history_overlay']
        self.assertTrue(all(os.environ.get(key)==value for key,value in history['environment'].items()))
        from robustness_runtime_projection import source_provenance
        origin=source_provenance(o.SDK,dict(binding_source_root_commit='746171d0de46eba27c8c367fe99273c4753fc139',
            binding_source_bin_commit='0132b37421544ea1f650c7c05c2cb4e25d73e745'))
        self.assertTrue(origin['original_gitlink_and_ancestry_verified'])
        self.assertEqual(origin['execution_root_commit'],p.ROOT)
        from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
        folder=o.locations('preflight')[2]/'actual-actor-source-probe'
        with OwnedWorker(python=sys.executable,entry=o.OWN/o.ACTORS['controller'],arguments=['--source-role-probe'],
                         output=folder,memory_bytes=22*o.GIB,maximum_processes=64,maximum_wall_seconds=216000) as job:
            result=job.wait()
        self.assertTrue(o.natural(result));reader=o.actual_reader(p,binding)
        self.assertEqual(reader.owned(folder,o.SCRIPTS/'run_robustness_control_controller.py',22*o.GIB,64,216000)[0],result)
        with self.assertRaises(ValueError):
            reader.owned(folder,o.SCRIPTS/'run_robustness_control_slot.py',22*o.GIB,64,216000)
