"""Resource/launch safeguards; no scientific DATA reader or Native execution."""
import json
from pathlib import Path
import tempfile
import unittest
import uuid

from Scripts.StructTrain.TimeLearner.dendr_execution_profiles import training_profile,GIB
from Scripts.StructTrain.TimeLearner.dendr_condition_requests import stage_for_host
from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext,initialize
from Scripts.StructTrain.TimeLearner.external_archive import store


class PortableExecution(unittest.TestCase):
    def test_native_and_parent_never_exceed_existing_main_demand(self):
        for host in ('Elder','Jump12','M40'):
            p=training_profile(host)
            self.assertLessEqual(p['native_memory_bytes']+p['controller_memory_during_native_bytes'],p['worker_memory_bytes'])
            self.assertLessEqual(p['native_memory_bytes'],16*GIB)
            self.assertEqual(p['source_ceiling_bytes'],32*GIB)

    def test_local_restore_accounts_for_both_archive_copies_and_expanded_tree(self):
        for host in ('Jump12','M40'):
            p=training_profile(host);source=p['source_ceiling_bytes'];archive=p['maximum_archive_bytes']
            self.assertGreaterEqual(p['worker_disk_bytes'],2*source+2*archive+16*1024**2)
            self.assertGreaterEqual(p['worker_disk_bytes'],2*source+16*1024**2)  # failed oversize packing, before restoration
            self.assertGreaterEqual(p['primary_disk_bytes'],archive+16*1024**2)
        self.assertEqual(training_profile('Jump12')['local_floor_bytes'],32*GIB)
        self.assertEqual(training_profile('M40')['local_floor_bytes'],64*GIB)

    def test_small_worker_cannot_be_assigned_the_mass_native_profile(self):
        with self.assertRaisesRegex(ValueError,'training_profile_not_admitted'):
            stage_for_host(Path('.'),None,'unused',None,'Worker4','fixture')

    def fixture(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup);base=Path(t.name).resolve()
        root=base/'primary';archive_id=str(uuid.uuid4());storage_id=str(uuid.uuid4())
        initialize(root,study_id='dendr-timelearner2',archive_id=archive_id,storage_id=storage_id,role='primary')
        return base,ArchiveContext(root,'dendr-timelearner2',archive_id,storage_id,'primary')

    def test_five_completed_profiles_do_not_open_mass_launch(self):
        base,ctx=self.fixture();path=base/'gate.json'
        path.write_text(json.dumps(dict(kind='dendr_timelearner2_eight_profile_resource_admission',
            validity='valid',mass_series_admitted=True,pilot_terminals=[{}]*5)))
        with self.assertRaisesRegex(ValueError,'eight_profiles_required'):
            stage_for_host(base,ctx,'unused',store(path,ctx),'Elder','fixture')
        self.assertFalse((ctx.root/'incoming').exists())

    def test_eight_declarations_without_actual_terminal_objects_are_rejected(self):
        base,ctx=self.fixture();path=base/'gate.json'
        path.write_text(json.dumps(dict(kind='dendr_timelearner2_eight_profile_resource_admission',
            validity='valid',mass_series_admitted=True,pilot_terminals=[{}]*8)))
        with self.assertRaises((ValueError,KeyError)):
            stage_for_host(base,ctx,'unused',store(path,ctx),'M40','fixture')
        self.assertFalse((ctx.root/'incoming').exists())


if __name__=='__main__':unittest.main()
