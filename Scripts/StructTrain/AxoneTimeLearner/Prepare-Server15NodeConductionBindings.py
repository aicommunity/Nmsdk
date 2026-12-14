"""Check real admission parents and publish source-only P1 node bindings."""
from __future__ import annotations
import argparse
import copy
import importlib.util
import json
import os
from pathlib import Path
import socket
import sys
import unittest

SDK=Path(r'C:\Projects\nmsdk-axone-sdks\2afbe214')
DATA=Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
CTL=Path(r'C:\Projects\nmsdk-axone-control')


def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--producer-root',required=True)
    p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if os.name!='nt' or socket.gethostname().upper()!='AQUA3060':raise RuntimeError('node_conduction_prepare_server15')
    sys.dont_write_bytecode=True;own=Path(__file__).parent
    sys.path[:0]=[str(own),str(SDK),str(SDK/'Scripts/StructTrain/AxoneTimeLearner')]
    import node_conduction_binding as binding
    from Scripts.StructTrain.AxoneTimeLearner import conduction_runtime as runtime
    from Scripts.StructTrain.AxoneTimeLearner import conduction_primary_claim as claims
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    e=runtime.e;out=a.output.resolve()
    if out.exists() or not out.is_relative_to(CTL):raise RuntimeError('node_conduction_prepare_fresh_output')
    out.mkdir()
    # New node-control package kinds belong to the published auxiliary adapter,
    # not the older sealer frozen with the compiled SDK.
    path=own/'Seal-Server15Attempt.py'
    spec=importlib.util.spec_from_file_location('node_conduction_prepare_seal',path)
    seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)
    seal.root_identity(DATA,runtime.h.ARCHIVE)
    closure=source_closure(SDK)
    if closure['root']['head']!=binding.ROOT:raise RuntimeError('node_conduction_prepare_frozen_sdk')
    actual={}
    for tag,num in (('n08',1),('n14',2)):
        actual[tag]=binding.read(DATA/'Experiments'/f'node-group-2afbe214-{tag}-01-analysis-{num:02}'/'result.json')
    originals=e.cases(SDK);ids=[r['id'] for r in originals]
    cpp=e.source_record(SDK,'Tests/Integration/Libraries/Test_PulseLib_AxoneBurstDiagnostic.cpp')['canonical_lf_sha256']
    trees={m:runtime.control._git(SDK/m,'rev-parse','HEAD^{tree}') for m in ('Libraries/Nmsdk-PulseLib','Rdk')}
    class SourceTests(unittest.TestCase):
        def test_actual_node_qualifications(self):
            for tag,value in actual.items():binding.qualified_node(value,tag)

        def test_closed_execution_is_distinct_from_completed_analysis(self):
            for value in actual.values():
                group=binding.read(Path(value['group_pointer']))
                self.assertIs(group['status']['analysis_complete'],False)
                self.assertIs(value['analysis_complete'],True)

        def test_mutated_actual_node_qualification_is_refused(self):
            for tag,value in actual.items():
                for key,bad in (('analysis_complete',False),('schema_version',True),('parallel_workers',9),
                    ('parallel_windows',89),('total_qualification_windows',98),('samples_per_window',30000),
                    ('common_native_overlap_seconds',0),('common_native_overlap_seconds',float('inf')),
                    ('common_native_overlap_seconds',float('nan')),('all_native_and_outer_jobs_closed',False),
                    ('temporary_archive_drive_released',False),('compiled_root_commit','0'*40)):
                    changed=copy.deepcopy(value);changed[key]=bad
                    with self.subTest(node=tag,key=key,bad=bad),self.assertRaises(ValueError):
                        binding.qualified_node(changed,tag)

        def test_partition_covers_every_original_condition_once(self):
            groups=binding.batches(ids)
            self.assertEqual(len(groups),47);self.assertEqual([len(g['condition_ids']) for g in groups],[10]*46+[8])
            self.assertEqual([i for g in groups for i in g['condition_ids']],sorted(ids))
            self.assertEqual([g['node'] for g in groups],['n08' if i%2==0 else 'n14' for i in range(47)])

        def test_duplicate_or_incomplete_inventory_is_refused(self):
            for changed in (ids[:-1],ids[:-1]+[ids[0]]):
                with self.assertRaises(ValueError):binding.batches(changed)

        def test_primary_identity_matches_previous_bound_matrix(self):
            for original in originals:
                old=binding.read(SDK/(runtime.DIRECTORY+'cases/'+original['id']+'.json'))
                prior=runtime.source_projection(old)
                self.assertEqual(original,prior)
                self.assertEqual(claims.identity(original,trees,cpp),claims.identity(prior,trees,cpp))

        def test_changed_science_cannot_reuse_primary_identity(self):
            original=originals[0];changed=copy.deepcopy(original);changed['source_pulse_width_s']*=2
            self.assertNotEqual(claims.identity(original,trees,cpp)[0],claims.identity(changed,trees,cpp)[0])
    with (out/'source-tests.log').open('x',encoding='utf-8') as log:
        tests=unittest.TextTestRunner(stream=log,verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(SourceTests))
    if not tests.wasSuccessful() or tests.skipped:raise RuntimeError('node_conduction_prepare_source_tests_failed')
    generated=binding.prepare(SDK,DATA,out/'files',a.producer_root,seal)
    if source_closure(SDK)!=closure:raise RuntimeError('node_conduction_prepare_sdk_changed')
    index=out/'files'/binding.DIRECTORY/'index.json'
    result=dict(kind='axone_node_conduction_binding_preparation',schema_version=1,
        producer_root=a.producer_root,compiled_root_commit=binding.ROOT,source_tests=tests.testsRun,
        source_test_failures=len(tests.failures),source_test_errors=len(tests.errors),
        files=len(generated['files']),conditions=468,groups=47,models_executed=False,
        primary_claims_acquired=0,runtime_execution_allowed=False,new_cpp_metadata_executions=0,
        index=binding.record(index),generator=binding.record(own/'node_conduction_binding.py'),
        auxiliary_archive_adapter=binding.record(path),
        sdk_unchanged=True,source_tests_passed=True)
    (out/'result.json').write_bytes(binding.encoded(result));print(json.dumps(result));return 0


if __name__=='__main__':raise SystemExit(main())
