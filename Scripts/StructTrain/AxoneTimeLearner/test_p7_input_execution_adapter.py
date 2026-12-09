"""New routing/import/role checks only; qualified459 cases are never rerun."""
import ast
import copy
import importlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import p7_input_execution_adapter as adapter
import p7_input_control_operations as operations

ACTUAL_LIBRARY=None
ACTUAL_BINDING=None
ACTUAL_ARTIFACT_BEFORE=None
OUTPUT_ROOT=None


class InputExecution(unittest.TestCase):
    def setUp(self):
        if ACTUAL_LIBRARY is None or ACTUAL_BINDING is None or ACTUAL_ARTIFACT_BEFORE is None:
            raise RuntimeError('actual_server15_closed_source_context_required')

    def test_slot_changes_only_the_fresh_python_gate_entry(self):
        raw=(operations.VIEW/'Scripts/StructTrain/AxoneTimeLearner'/adapter.BASE['slot'][0]).read_bytes()
        before=ast.parse(adapter.checked('slot',raw));after=adapter.route_slot(raw)
        command=next(n for n in ast.walk(after) if isinstance(n,ast.Assign) and [ast.unparse(t) for t in n.targets]==['command'])
        self.assertEqual(ast.unparse(command.value.elts[4]),'str(PROFILE_GATE_ENTRY)')
        command.value.elts[4]=ast.parse("str(source/c.b.h.SCRIPTS/'Run-Server15NativeGate.py')",mode='eval').body
        self.assertEqual(ast.dump(before,include_attributes=False),ast.dump(after,include_attributes=False))

    def test_controller_routes_two_entries_and_preserves_the_original_parity_module(self):
        p=ACTUAL_LIBRARY;raw=(p.SCRIPTS/p.BASE['controller'][0]).read_bytes()
        before,_=p.transformed('controller',raw);after=adapter.route_controller(before)
        worker=next(n for n in after.body if isinstance(n,ast.FunctionDef) and n.name=='worker')
        entry=next(n for n in ast.walk(worker) if isinstance(n,ast.Assign) and [ast.unparse(t) for t in n.targets]==['entry'])
        self.assertEqual(ast.unparse(entry.value),'Path(PROFILE_SLOT_ENTRY)')
        entry.value=ast.parse("x.source/c.b.h.SCRIPTS/'run_robustness_control_slot.py'",mode='eval').body
        changed=[]
        for node in ast.walk(worker):
            if isinstance(node,ast.Call) and ast.unparse(node.func)=='OwnedWorker':
                kw=next(k for k in node.keywords if k.arg=='entry')
                if ast.unparse(kw.value)=='Path(PROFILE_CASE_READER_ENTRY)':
                    kw.value=ast.Name(id='reader',ctx=ast.Load());changed.append(1)
        self.assertEqual(changed,[1])
        self.assertEqual(ast.dump(before,include_attributes=False),ast.dump(after,include_attributes=False))

    def test_new_family_separates_old_attempt_with_all_eleven_original_cases(self):
        p=ACTUAL_LIBRARY;controller=p.load_base('controller','P7_input460_test_names')
        before=ACTUAL_ARTIFACT_BEFORE;root=before['context']['execution_root'];condition=before['controlled_condition_id']
        names=controller.names(root,condition);new=adapter.family(root,condition)
        self.assertNotEqual(new,before['control_family'])
        self.assertRegex(new,r'^p7wc-[0-9a-f]{8}-[0-9a-f]{12}$')
        self.assertEqual(set(names['cases']),set(controller.c.CASES))
        self.assertEqual(len(set(names['cases'].values())),11)
        self.assertTrue(all(name.startswith(new+'-') for name in names['cases'].values()))

    def test_preflight_projection_changes_only_output_family(self):
        before=copy.deepcopy(ACTUAL_ARTIFACT_BEFORE);projected=adapter.project_preflight(before)
        self.assertNotEqual(before['control_family'],projected['control_family'])
        projected['control_family']=before['control_family'];self.assertEqual(projected,before)

    def test_scoped_import_restores_both_original_aliases_on_exception(self):
        capacity,_=operations.capacity_binding(ACTUAL_LIBRARY)
        original=importlib.import_module(capacity.BASE_MODULE)
        package=importlib.import_module(capacity.BASE_MODULE.rsplit('.',1)[0])
        raw=(operations.VIEW/'Scripts/StructTrain/AxoneTimeLearner/native_input_bundle.py').read_bytes()
        with self.assertRaisesRegex(RuntimeError,'intentional_scope_exit'):
            with adapter.installed_bundle(capacity,raw) as current:
                self.assertIs(importlib.import_module(capacity.BASE_MODULE),current)
                self.assertIs(package.native_input_bundle,current)
                self.assertEqual(current.MAXIMUM_MEMBERS,64)
                raise RuntimeError('intentional_scope_exit')
        self.assertIs(importlib.import_module(capacity.BASE_MODULE),original)
        self.assertIs(package.native_input_bundle,original)
        self.assertEqual(original.MAXIMUM_MEMBERS,32)

    def test_six_actual_entries_import_the_qualified_capacity_in_fresh_isolated_processes(self):
        for role,entry in operations.ACTORS.items():
            with self.subTest(role=role):
                result=subprocess.run([sys.executable,'-I','-S','-B',str(operations.OWN/entry),'--source-role-probe'],
                    capture_output=True,timeout=120,creationflags=0x08000000)
                self.assertEqual(result.returncode,0,result.stderr.decode(errors='replace'))
                self.assertEqual(json.loads(result.stdout),dict(role=role,actual_entry=str(operations.OWN/entry),
                    maximum_members=64,models_executed=False,compiler_executed=False))

    def test_entry_budget_mapping_is_exact_for_all_replaced_owned_roles(self):
        specs=(('run_robustness_control_controller.py','controller',22*1024**3,64,216000),
               ('Analyze-Server15RobustnessControlAggregate.py','reader',2*1024**3,8,3600),
               ('run_robustness_control_slot.py','slot',2*1024**3,16,86700),
               ('Analyze-Server15RobustnessWindowControl.py','case_reader',2*1024**3,8,3600))
        for name,role,memory,processes,wall in specs:
            for root in (operations.SDK,operations.VIEW):
                entry=root/'Scripts/StructTrain/AxoneTimeLearner'/name
                self.assertEqual(operations.actual_entry(entry,memory,processes,wall),operations.OWN/operations.ACTORS[role])
                with self.assertRaisesRegex(ValueError,'actual_entry_budget'):
                    operations.actual_entry(entry,memory,processes,wall+1)

    def test_independent_capacity_receipt_rejects_profile_and_bundle_substitution(self):
        capacity,_=operations.capacity_binding(ACTUAL_LIBRARY)
        create,verify=operations.input_receipts(ACTUAL_BINDING,capacity,
            dict(kind='metadata_test_fixture_not_process_attestation',slot_job_membership_observed=True))
        with tempfile.TemporaryDirectory(prefix='receipt-fixture-',dir=OUTPUT_ROOT) as temp:
            root=Path(temp).resolve(strict=True);bundle=root/'external-inputs.bundle.json'
            rows=[dict(name='fixture',path=str(root/'fixture.dat'),bytes=1,sha256='0'*64)]
            # Only exercise the independent role-binding layer here. The
            # complete original verify_gate is retained and runs separately.
            bundle.write_bytes(json.dumps(dict(members=[dict(declaration=rows[0])])).encode())
            declaration=dict(name='exact_input_bundle',**operations.record(bundle))
            create(rows,bundle,declaration);verify(root)
            receipt=root/'input-capacity-profile.json';original=receipt.read_bytes()
            for change in ('profile','compiled_identity'):
                value=json.loads(original)
                if change=='profile':value['operational_binding']['qualified_input_capacity']['profile']['maximum_members']=32
                else:value['compiled_runtime_identity_modified']=True
                receipt.write_bytes(json.dumps(value).encode())
                with self.assertRaisesRegex(ValueError,'independent_actual_input_capacity_binding'):verify(root)
            receipt.write_bytes(original);bundle.write_bytes(bundle.read_bytes()+b' ')
            with self.assertRaisesRegex(ValueError,'independent_actual_input_capacity_binding'):verify(root)
