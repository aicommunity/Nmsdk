"""New provenance/path counterexamples; no old suite or model execution."""
import ast
import copy
from pathlib import Path
import unittest

import full_bound_p7_artifacts as legacy
import full_bound_p7_build as full
import full_bound_p7_repaired_artifacts as subject
from test_full_bound_p7_artifacts import fixture as old_fixture, reference, runtime_record
from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity,digest_json


def fixture():
    old,proof,execution=old_fixture()
    proof.update(**subject.EXECUTION,execution_source=copy.deepcopy(subject.EXECUTION),
                 wrapper_producer_root=subject.WRAPPER['root_commit'],wrapper_producer_bin=subject.WRAPPER['bin_commit'],
                 wrapper_source_descriptor=copy.deepcopy(subject.DESCRIPTOR),wrapper_record=dict(bytes=10,sha256='b'*64),
                 actual_execution_sdk_records=[copy.deepcopy(subject.SDK_PROOF),reference('a'),reference('b'),reference('c')],
                 derivative_route=full.CLOSED436_ROUTE,source_authoring_route='closed434-source02',
                 source_derivative_publication=reference(full.CLOSED436),
                 source_authoring_publication=reference(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\bound-p7-author434-02\publication.json'),
                 actual_closed_derivative_source_readback=True,actual_closed_catalogue_handoff_readback=True)
    import bound_p7_authoring
    proof['catalogue_publication']=copy.deepcopy(bound_p7_authoring.CLOSED432_RECORD)
    proof.pop('actual_closed410_source_readback');proof.pop('actual_closed375_handoff_readback')
    execution['root']['head']=subject.EXECUTION['root_commit']
    execution['Bin'].update(head=subject.EXECUTION['bin_commit'],recorded_gitlink=subject.EXECUTION['bin_commit'])
    identity=proof['execution_source_identity'];identity.update(execution_root=subject.EXECUTION['root_commit'],
        bin_commit=subject.EXECUTION['bin_commit'],execution_source_closure=copy.deepcopy(execution))
    proof['compiled_test_source_origin'].update(control_root_commit=subject.EXECUTION['root_commit'],bin_commit=subject.EXECUTION['bin_commit'])
    proof['executable']['path']=str(subject.BUILD/'runtime'/subject.EXE)
    owner=old[str(legacy.OWNER)];owner['verification']=reference(subject.PROOF)
    descriptor=dict(kind='axone_full_P7_closed_SDK_build_repair449_source',schema_version=1,
        **subject.WRAPPER,execution_source=copy.deepcopy(subject.EXECUTION),entry_record=copy.deepcopy(proof['wrapper_record']),
        workspace_path='Scripts/StructTrain/AxoneTimeLearner/Operations/p7-first448/build-full-p7448.py')
    documents={str(subject.OWNER):owner,str(subject.PROOF):proof,str(subject.JOB_IDENTITY):old[str(legacy.JOB_IDENTITY)],
               subject.DESCRIPTOR['path']:descriptor}
    return documents,proof,execution


class RepairedP7Artifacts(unittest.TestCase):
    def gate(self,documents):
        return subject.closed_build(reference(subject.OWNER),reference(subject.JOB_IDENTITY),lambda ref:documents[ref['path']])

    def test_exact_distinct_source_roles_are_admitted(self):
        documents,proof,unused=fixture();result=self.gate(documents)
        self.assertEqual(result['build']['root_commit'],subject.EXECUTION['root_commit'])
        self.assertNotEqual(proof['root_commit'],proof['wrapper_producer_root'])

    def test_wrapper_cannot_be_substituted_for_execution_or_reversed(self):
        for key in ('root_commit','bin_commit','wrapper_producer_root','wrapper_producer_bin'):
            documents,proof,unused=fixture();proof[key]='a'*40
            with self.subTest(key=key),self.assertRaises(ValueError):self.gate(documents)

    def test_descriptor_bytes_source_or_entry_cannot_change(self):
        for mode in ('hash','root','entry','sdk'):
            documents,proof,unused=fixture();descriptor=documents[subject.DESCRIPTOR['path']]
            if mode=='hash':proof['wrapper_source_descriptor']['sha256']='f'*64
            elif mode=='root':descriptor['root_commit']='f'*40
            elif mode=='entry':descriptor['entry_record']['sha256']='f'*64
            else:descriptor['execution_source']['bin_commit']='f'*40
            with self.subTest(mode=mode),self.assertRaises(ValueError):self.gate(documents)

    def test_closed_sdk_proof_and_canonical_route_are_required(self):
        for mode in ('sdk','route','legacy'):
            documents,proof,unused=fixture()
            if mode=='sdk':proof['actual_execution_sdk_records'].pop(0)
            elif mode=='route':proof['derivative_route']='closed410'
            else:
                proof.pop('derivative_route');proof.update(actual_closed410_source_readback=True,actual_closed375_handoff_readback=True)
            with self.subTest(mode=mode),self.assertRaises(ValueError):self.gate(documents)

    def test_original_failed_attempt_paths_are_not_rebound(self):
        documents,proof,unused=fixture()
        with self.assertRaises(ValueError):subject.closed_build(reference(legacy.OWNER),reference(legacy.JOB_IDENTITY),lambda ref:documents[ref['path']])
        proof['executable']['path']=str(legacy.BUILD/'runtime'/subject.EXE)
        with self.assertRaises(ValueError):self.gate(documents)

    def test_reduced_scope_model_calls_and_forced_jobs_still_fail(self):
        for mode in ('cases','model','forced','origin'):
            documents,proof,unused=fixture()
            if mode=='cases':proof['linked_bound_p7_inventory']['scientific_cases']=54
            elif mode=='model':proof['model_calculate_calls']=1
            elif mode=='forced':documents[str(subject.OWNER)]['owned_job']['descendants_terminated']=True
            else:proof['compiled_test_source_origin']['cpp_root_commit']='f'*40
            with self.subTest(mode=mode),self.assertRaises(ValueError):self.gate(documents)

    def arguments(self):
        unused,proof,execution=fixture();runtime=subject.BUILD/'runtime'
        return dict(proof=proof,execution_closure=execution,executable=runtime_record(runtime/subject.EXE,3),
            app_ini=runtime_record(runtime/'NeuroModelerConsole.ini'),compiler=runtime_record(r'C:\toolchain\cl.exe'),
            libraries=[runtime_record(runtime/'Qt5Core.dll')],
            backend=runtime_record('C:/Projects/nmsdk-axone-sdks/4683d09e/Scripts/StructTrain/TimeLearner/windows_process.py'),
            flags={},auxiliary={'qt.conf':runtime_record(runtime/'qt.conf')},loader_environment={},
            identity=runtime_content_identity,digest=digest_json)

    def test_runtime_binds_both_roles_and_backend_before_fingerprint(self):
        arguments=self.arguments();calls=[]
        def identity(value):
            calls.append(value['build_flags']['windows_backend_sha256'])
            self.assertEqual(value['build_flags']['build_wrapper_root'],subject.WRAPPER['root_commit'])
            return runtime_content_identity(value)
        arguments['identity']=identity;value=subject.manifest(**arguments)
        self.assertEqual(calls,['c'*64]);self.assertEqual(value['runtime_fingerprint'],digest_json(value['runtime_identity']))
        self.assertEqual(value['build_flags']['execution_root'],subject.EXECUTION['root_commit'])

    def test_backend_source_closure_and_runtime_location_guards_remain(self):
        for mode in ('backend','source','exe'):
            arguments=self.arguments()
            if mode=='backend':arguments['backend']['path']='C:/Projects/nmsdk-axone-sdks/686dbaf1/Scripts/StructTrain/TimeLearner/windows_process.py'
            elif mode=='source':arguments['execution_closure']['root']['head']='f'*40
            else:arguments['executable']['path']=str(legacy.BUILD/'runtime'/subject.EXE)
            with self.subTest(mode=mode),self.assertRaises(ValueError):subject.manifest(**arguments)

    def test_all_physical_closed_build_checks_retain_the_original_AST(self):
        def function(module,name):
            return next(n for n in ast.parse(Path(module.__file__).read_bytes()).body if isinstance(n,ast.FunctionDef) and n.name==name)
        left=function(legacy,'closed_build');right=function(subject,'closed_build')
        class Normalize(ast.NodeTransformer):
            def visit_Call(self,node):
                if isinstance(node.func,ast.Name) and node.func.id=='wrapper_origins':
                    return ast.parse("proof['wrapper_producer_root'] == proof['root_commit']",mode='eval').body
                return self.generic_visit(node)
        right=Normalize().visit(right)
        self.assertEqual(ast.dump(left,include_attributes=False),ast.dump(right,include_attributes=False))


if __name__=='__main__':unittest.main()
