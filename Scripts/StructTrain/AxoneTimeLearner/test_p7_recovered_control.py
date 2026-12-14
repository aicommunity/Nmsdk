"""New source-role counterexamples from bounded real artifact metadata.

MemoryEvidence is an explicitly nonphysical fixture. Only the subsequent
PhysicalEvidence preflight can admit actual files; no Native is run here.
"""
import ast
import copy
import hashlib
import json
import os
from pathlib import Path, PureWindowsPath
import unittest

from Scripts.StructTrain.AxoneTimeLearner.test_p7_control_runtime_guard import MemoryEvidence,key
from Scripts.StructTrain.AxoneTimeLearner import p7_control_runtime_bridge as legacy_bridge
from Scripts.StructTrain.AxoneTimeLearner import p7_control_runtime_guard as legacy_guard
from Scripts.StructTrain.AxoneTimeLearner import p7_control_operational as legacy_op
from Scripts.StructTrain.AxoneTimeLearner import p7_control_operational_entry as legacy_entry
import p7_recovered_control_runtime_bridge as bridge
import p7_recovered_control_runtime_guard as guard
import p7_recovered_control_operational as op
import p7_recovered_control_operational_entry as entry


class FixtureEvidence(MemoryEvidence):
    def bound(self,row,maximum=1024**2):
        self.hash_bound(row);name=key(row['path'])
        if name not in self.docs:
            path=Path(row['path']);assert path.stat().st_size<=maximum
            raw=path.read_bytes()
            assert len(raw)==row['bytes'] and hashlib.sha256(raw).hexdigest()==row['sha256']
            self.docs[name]=json.loads(raw)
        return copy.deepcopy(self.docs[name])


def fixture():
    p=json.loads(Path(os.environ['AXONE_P7_RECOVERED_POLICY']).read_bytes())
    spec=copy.deepcopy(p['guard_request']);io=FixtureEvidence()
    owner=io.bound(spec['artifact_owner']);admission=io.bound(owner['verification'])
    manifest=io.bound(admission['runtime_manifest']);context=io.bound(spec['recovered_context'])
    io.manifest=manifest;io.inventory=admission['runtime_inventory']
    io.base_flags={k:v for k,v in manifest['build_flags'].items() if k in bridge.BUILD_KEYS}
    ci=spec['compiler_info'];io.compiler_info=dict(path=ci['path'],size=ci['bytes'],sha256=ci['sha256'])
    io.closure=manifest['source_closure'];io.corpus_inventory=context['common_corpus']
    before=guard.preflight(spec,io)
    return spec,io,before


def resign(manifest):
    manifest['runtime_identity']=bridge.runtime_content_identity(manifest)
    manifest['runtime_fingerprint']=bridge.digest_json(manifest['runtime_identity'])


def functions(module):
    return {n.name:n for n in ast.parse(Path(module.__file__).read_bytes()).body if isinstance(n,ast.FunctionDef)}


class Normalize(ast.NodeTransformer):
    def visit_alias(self,node):
        node.name=node.name.replace('p7_recovered_control_','p7_control_')
        return node
    def visit_Constant(self,node):
        if type(node.value) is str:
            node.value=node.value.replace('p7_recovered_control_','p7_control_').replace('p7-recovered-control452','p7-bound-control426')
            node.value=node.value.replace('recovered-p7-control452','bound-p7-control426')
            node.value=node.value.replace('closed_artifact451_and_negative449_bound','closed_411_and_412_bound')
            node.value=node.value.replace('axone_recovered_P7_control_operational_protocol','axone_bound_P7_control_operational_protocol')
        return node
    def visit_keyword(self,node):
        if node.arg=='artifact451_and_negative449_rechecked':node.arg='closed_411_and_412_rechecked'
        return self.generic_visit(node)


class RecoveredP7ControlTests(unittest.TestCase):
    def test_exact_closed_completion_and_negative_build_are_distinct(self):
        spec,io,before=fixture()
        self.assertTrue(before['closed_artifact451_and_negative449_bound'])
        self.assertFalse(before['context']['original_build_owner_promoted'])
        self.assertFalse(before['native_execution_authorized'])
        self.assertFalse(io.docs[key(spec['build_owner']['path'])]['complete'])
        self.assertTrue(io.docs[key(spec['artifact_owner']['path'])]['complete'])

    def test_wrapper_cannot_replace_the_execution_source(self):
        spec,io,unused=fixture();context=io.docs[key(spec['recovered_context']['path'])]
        context['wrapper_producer_root']=context['root_commit']
        with self.assertRaises(ValueError):guard.preflight(spec,io)

    def test_recovered_context_cannot_be_relabelled_a_successful_build(self):
        spec,io,unused=fixture();io.docs[key(spec['recovered_context']['path'])]['complete']=True
        with self.assertRaises(ValueError):guard.preflight(spec,io)

    def test_resigned_manifest_cannot_promote_the_failed_origin(self):
        spec,io,unused=fixture();m=io.docs[key(guard.ARTIFACT_MANIFEST)]
        m['build_flags']['original_build_natural_closure']='true';resign(m)
        owner=io.docs[key(spec['artifact_owner']['path'])]
        io.docs[key(owner['verification']['path'])]['runtime_fingerprint']=m['runtime_fingerprint']
        with self.assertRaises(ValueError):guard.preflight(spec,io)

    def test_original_failed_artifact_owner_cannot_be_promoted(self):
        spec,io,unused=fixture();owner=io.docs[key(spec['artifact_owner']['path'])]
        admission=io.docs[key(owner['verification']['path'])]
        io.docs[key(admission['original_artifact_owner']['path'])]['complete']=True
        with self.assertRaises(ValueError):guard.preflight(spec,io)

    def test_completion_and_runtime_producer_roles_cannot_be_swapped(self):
        spec,io,unused=fixture();owner=io.docs[key(spec['artifact_owner']['path'])]
        admission=io.docs[key(owner['verification']['path'])]
        admission['runtime_producer_root']=admission['producer_root']
        with self.assertRaises(ValueError):guard.preflight(spec,io)

    def test_completion_controller_is_physically_hash_bound(self):
        spec,io,unused=fixture();io.bad.add(key(guard.C/'finish-retained-codegen451.py'))
        with self.assertRaisesRegex(ValueError,'fixture_physical_hash_mismatch'):guard.preflight(spec,io)

    def test_failed_legacy_attempt_paths_cannot_supply_artifact_source(self):
        spec,io,unused=fixture();spec['artifact_source']['path']=str(guard.C/'full-p7-artifacts412-source-01/source.json')
        with self.assertRaises(ValueError):guard.preflight(spec,io)

    def test_all_runtime_copy_and_capture_helpers_retain_the_original_AST(self):
        old,new=functions(legacy_bridge),functions(bridge)
        self.assertEqual(set(old),set(new))
        for name in set(old)-{'admit_artifact'}:
            with self.subTest(name=name):self.assertEqual(ast.dump(old[name]),ast.dump(new[name]))

    def test_physical_adapter_postflight_and_frozen_phase_algorithms_are_retained(self):
        def cls(module):return next(n for n in ast.parse(Path(module.__file__).read_bytes()).body if isinstance(n,ast.ClassDef) and n.name=='PhysicalEvidence')
        self.assertEqual(ast.dump(cls(legacy_guard)),ast.dump(cls(guard)))
        left=functions(legacy_guard)['postflight'];right=Normalize().visit(functions(guard)['postflight'])
        self.assertEqual(ast.dump(left),ast.dump(right))
        for old,new,names in ((legacy_op,op,set(functions(legacy_op))),
            (legacy_entry,entry,{'record','read','save','git','load','locations','declaration','imports','source_binding',
                                 'previous','claim','run_child','wait_control_host','main'})):
            a,b=functions(old),functions(new)
            for name in names:
                with self.subTest(module=old.__name__,function=name):
                    self.assertEqual(ast.dump(a[name]),ast.dump(Normalize().visit(b[name])))


if __name__=='__main__':unittest.main()
