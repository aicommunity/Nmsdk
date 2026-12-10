"""Eight new real-context controls; qualified461/460/459 suites are retained."""
import copy
import json
from pathlib import Path
import subprocess
import sys
import unittest

import p7_complete_control_operations as operations
import p7_complete_control_runtime as runtime

ACTUAL_LIBRARY=None
ACTUAL_BINDING=None
ACTUAL_BASE=None
ACTUAL_PLAN=None


class CompleteRuntime(unittest.TestCase):
    def setUp(self):
        if ACTUAL_BASE is None:raise RuntimeError('real_complete_server15_context_required')
        io=ACTUAL_BASE['io'];refs=ACTUAL_BINDING['artifact465']
        self.docs=[io.bound(refs[k]) for k in ('owner','proof','identity','runtime','context')]
        self.old=ACTUAL_BASE['before']['legacy_artifact_context']
        self.bridge=ACTUAL_BASE['guard'].bridge
        self.natural=operations.legacy().operations().natural

    def accepted(self,docs):return runtime.accepted(*docs,self.old,self.bridge,self.natural)
    def reject(self,change):
        docs=copy.deepcopy(self.docs);change(docs)
        with self.assertRaises((ValueError,KeyError)):self.accepted(docs)

    def test_real_new_artifact_context(self):
        self.assertEqual(self.accepted(self.docs),ACTUAL_BASE['before']['context'])
        self.assertNotEqual(self.docs[3]['runtime_fingerprint'],self.old['artifact_fingerprint'])

    def test_failed_reader_owner_is_rejected(self):self.reject(lambda d:d[0].update(returncode=1))
    def test_old_corpus_manifest_is_rejected(self):
        self.reject(lambda d:d[3]['build_flags'].update(common_corpus_directory=r'C:\Projects\axp7-fade7f5a20c4-01'))
    def test_old_executable_inventory_is_rejected(self):
        self.reject(lambda d:d[4]['runtime_inventory'].update({runtime.EXE:self.old['runtime_inventory'][runtime.EXE]}))
    def test_negative_build_promotion_is_rejected(self):
        self.reject(lambda d:d[1]['original_negative_origin'].update(original_build_owner_complete=True))

    def test_actual_plan_uses_new_exe_and_same_ten_workers(self):
        args=ACTUAL_PLAN['commands']['control']['arguments']
        self.assertEqual(Path(args[args.index('--runtime')+1]),runtime.RUNTIME)
        self.assertEqual(Path(args[args.index('--source-root')+1]),operations.VIEW)
        self.assertEqual(ACTUAL_PLAN['control_counts'],dict(serial=1,parallel=10,scientific_primary_replicates=0))
        self.assertEqual(ACTUAL_PLAN['commands']['control']['maximum_processes'],64)

    def test_all_six_actual_fresh_entries_keep_scoped64(self):
        for role,entry in operations.ACTORS.items():
            with self.subTest(role=role):
                result=subprocess.run([sys.executable,'-I','-S','-B',str(operations.OWN/entry),'--source-role-probe'],
                    capture_output=True,timeout=120,creationflags=0x08000000)
                self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
                self.assertEqual(json.loads(result.stdout),dict(role=role,actual_entry=str(operations.OWN/entry),
                    maximum_members=64,models_executed=False,compiler_executed=False))

    def test_exact_control_data_and_eleven_prospective_copies(self):
        before=ACTUAL_BASE['before'];old=Path(before['input_references']['control_plan']['path'])
        relative=old.relative_to(Path(r'C:\Projects\axp7-fade7f5a20c4-01'))
        self.assertEqual(old.read_bytes(),(runtime.CORPUS/relative).read_bytes())
        plan=json.loads(old.read_bytes())
        self.assertEqual((plan['source_model_count'],plan['source_task_count'],plan['parallel_workers']),(310,16740,10))
        fingerprints=set()
        for suffix in ('s0',*('p'+str(i) for i in range(10))):
            manifest=self.bridge.prospective_gate(before['context'],
                str(operations.D/'Runtime'/(ACTUAL_PLAN['control_family']+'-'+suffix+'-01')),
                loader_environment=before['context']['artifact_loader_environment'])
            fingerprints.add(manifest['runtime_fingerprint'])
            self.assertEqual(manifest['executable']['sha256'],self.docs[3]['executable']['sha256'])
        self.assertEqual(len(fingerprints),1)
