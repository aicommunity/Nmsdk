"""New bounded long-wall behavior on real Windows owned Python children.

No simulator, training, calibration or old suites. Long budgets finish quickly;
cancel/timeout use actual owned children and preserve their closed kernel data.
"""
import copy
import json
import os
from pathlib import Path
import sys
import threading
import time
import unittest

BACKEND=None
SOURCE=None
OUTPUT=None


class BoundedLongWallBackendTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if os.name!='nt':raise RuntimeError('real_windows_required_no_skip')
        if BACKEND is None or SOURCE is None or OUTPUT is None:raise RuntimeError('explicit_qualified_fixture_context_required')
        cls.root=Path(OUTPUT);cls.root.mkdir(exist_ok=False);cls.lock=cls.root/'worker.lock'
        from Scripts.StructTrain.TimeLearner.runtime import source_closure,file_record,digest_json,runtime_content_identity
        backend=file_record(Path(BACKEND.__file__))
        cls.manifest=dict(schema_version=2,windows_source_root=str(SOURCE),source_closure=source_closure(SOURCE),
            executable=file_record(Path(sys.executable)),app_ini=file_record(Path(__file__)),compiler=file_record(Path(sys.executable)),
            resolved_libraries=[file_record(p) for p in Path(sys.executable).parent.glob('*.dll')],loaded_process_files=None,
            windows_backend=backend,build_flags=dict(role='owned_windows_long_wall_fixture',windows_backend_sha256=backend['sha256'],
                windows_wall_budget_policy='bounded_7day_v1',windows_maximum_wall_seconds='604800'),
            loader_environment={k:os.environ.get(k) for k in ('PATH','QT_PLUGIN_PATH','QT_QPA_PLATFORM')})
        cls.manifest['runtime_identity']=runtime_content_identity(cls.manifest)
        cls.manifest['runtime_fingerprint']=digest_json(cls.manifest['runtime_identity'])

    def run_child(self,name,code,wall,**extra):
        result=BACKEND.execute(self.manifest,['-I','-S','-B','-c',code],self.root,self.root/name,
            memory_bytes=128*1024**2,maximum_processes=2,maximum_wall_seconds=wall,lock_file=self.lock,**extra)
        (self.root/(name+'-observed.json')).write_text(json.dumps(result,sort_keys=True,indent=2)+'\n',encoding='utf-8')
        return result

    def closed(self,name,result,execution):
        self.assertEqual(result['execution'],execution,result);self.assertEqual(result['validity'],'valid',result)
        self.assertTrue(result['all_processes_closed']);self.assertTrue(result['child_resumed'])
        owner=json.loads((self.root/name/'owned-process.json').read_bytes())
        request=json.loads((self.root/name/'request.json').read_bytes())
        self.assertEqual(owner['creation_filetime'],result['process_times']['creation_filetime'])
        self.assertGreater(int(result['process_times']['exit_filetime']),int(owner['creation_filetime']))
        self.assertEqual(owner['job_name'],request['job_name']);self.assertEqual(owner['job_name'],result['job_name'])
        self.assertEqual(owner['runtime_fingerprint'],self.manifest['runtime_fingerprint'])
        self.assertIsNone(result['scientific_verdict'])

    def test_real108000_second_budget_can_finish_without_waiting_its_deadline(self):
        name='traincal-r1-budget';result=self.run_child(name,'import time;print("first");time.sleep(.5)',108000)
        self.closed(name,result,'completed');self.assertEqual(result['returncode'],0);self.assertFalse(result['descendants_terminated'])

    def test_real187200_second_budget_can_finish_without_waiting_its_deadline(self):
        name='traincal-r2-budget';result=self.run_child(name,'import time;print("second");time.sleep(.5)',187200)
        self.closed(name,result,'completed');self.assertEqual(result['returncode'],0);self.assertFalse(result['descendants_terminated'])

    def test_real7day_budget_honors_cancel_of_started_owned_child(self):
        name='maximum-budget-cancel';marker=self.root/'actual-child-started.txt';cancel=self.root/'cancel.request'
        def cancellation():
            deadline=time.monotonic()+10
            while not marker.exists() and time.monotonic()<deadline:time.sleep(.01)
            if marker.exists():
                time.sleep(.5)
                cancel.write_text('cancel-owned-fixture',encoding='utf-8')
        thread=threading.Thread(target=cancellation);thread.start();started=time.monotonic()
        def monitor(state):
            if time.monotonic()-started>15:raise RuntimeError('actual_cancel_fixture_not_started')
        code='from pathlib import Path;import time;Path('+repr(str(marker))+').write_text("started");time.sleep(30)'
        try:result=self.run_child(name,code,604800,cancel_file=cancel,monitor=monitor)
        finally:thread.join(timeout=12)
        self.assertFalse(thread.is_alive());self.assertTrue(marker.exists());self.closed(name,result,'cancelled')

    def test_optin_keeps_the_callers_short_timeout(self):
        name='short-timeout';result=self.run_child(name,'import time;time.sleep(30)',5.)
        self.closed(name,result,'timeout')

    def refused(self,name,manifest,wall,reason):
        from Scripts.StructTrain.TimeLearner.native_evidence import EvidenceError
        with self.assertRaisesRegex(EvidenceError,reason):
            BACKEND.execute(manifest,[],self.root,self.root/name,memory_bytes=128*1024**2,maximum_processes=2,
                maximum_wall_seconds=wall,lock_file=self.lock)
        self.assertFalse((self.root/name).exists())

    def test_original_policy_stays24h_and_refuses_a_larger_budget(self):
        manifest=copy.deepcopy(self.manifest)
        del manifest['build_flags']['windows_wall_budget_policy'];del manifest['build_flags']['windows_maximum_wall_seconds']
        self.assertEqual(BACKEND.wall_budget_limit(manifest),86400)
        self.refused('no-optin',manifest,86401,'invalid_windows_wall_budget')

    def test_unknown_optin_policy_is_not_silently_accepted(self):
        manifest=copy.deepcopy(self.manifest);manifest['build_flags']['windows_wall_budget_policy']='unknown'
        self.refused('unknown-optin',manifest,108000,'invalid_windows_wall_budget_policy')

    def test_conflicting_optin_cap_is_rejected(self):
        manifest=copy.deepcopy(self.manifest);manifest['build_flags']['windows_maximum_wall_seconds']='999999'
        self.refused('wrong-cap',manifest,108000,'invalid_windows_wall_budget_policy')

    def test_missing_policy_cannot_add_an_implicit_larger_cap(self):
        manifest=copy.deepcopy(self.manifest);del manifest['build_flags']['windows_wall_budget_policy']
        self.refused('implicit-cap',manifest,108000,'invalid_windows_wall_budget_policy')

    def test_invalid_or_unbounded_wall_does_not_create_a_child(self):
        for n,value in enumerate((True,float('nan'),float('inf'),-.1,.09,604800.01)):
            self.refused('invalid-wall-'+str(n),self.manifest,value,'invalid_windows_wall_budget')
