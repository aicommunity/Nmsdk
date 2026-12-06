"""Exercise the full contract against the real frozen SDK; execute no Native."""
import copy,importlib.util,json,os,sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.dont_write_bytecode=True
CTL=Path(r'C:\Projects\nmsdk-axone-control');SDK=Path(r'C:\Projects\nmsdk-axone-sdks\732244a2')
OUT=CTL/'interleaved-native270-source-qualification-01';TOOLS=OUT/'source/Scripts/StructTrain/AxoneTimeLearner'
sys.path[:0]=[str(SDK)]

def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

c=load('cohort258_subject',TOOLS/'interleaved_foundations_contract.py')
g=load('cohort258_gate',TOOLS/'Run-Server15NativeGate.py')
declaration=json.loads((CTL/'interleaved-native270-source-01/source.json').read_bytes())
tools=dict(root_commit=declaration['root_commit'],records=[c.source_record(OUT/'source',n)for n in c.TOOLS])
recipe=c.contract(SDK,tools)

class CohortContract(unittest.TestCase):
    def test_new_unstarted195_wall_budget_is_exact_and_still_bounded(self):
        self.assertEqual(recipe['protocol_id'],'P8-interleaved-foundations-732244a2-v1')
        self.assertEqual(recipe['maximum_wall_seconds'],86400)
        self.assertEqual(recipe['maximum_memory_bytes'],8*1024**3)
        self.assertEqual(recipe['maximum_expected_primary_bytes'],8*1024**3)
        for seconds in(10800,86399,86401,0,-1):
            bad=copy.deepcopy(recipe);bad['maximum_wall_seconds']=seconds
            with self.subTest(seconds=seconds),self.assertRaises(ValueError):c.validate(bad,SDK)
    def test_published_old175_and_active153_recipes_are_not_rewritten(self):
        old=json.loads((CTL/'private-peer-native263-source-qualification-01/published/Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P8-private-peer-foundations-ce7def2e-v1.json').read_bytes())
        active=json.loads((CTL/'cohort-foundations260-native-source-01/protocol.json').read_bytes())
        self.assertEqual(old['maximum_wall_seconds'],10800)
        self.assertEqual(active['maximum_wall_seconds'],10800)
        self.assertEqual(old['expected_test_ids'],recipe['expected_test_ids'][:175])
        with self.assertRaises(ValueError):c.validate(old,SDK)
    def test_exact_real115_plus15_plus23_plus10_plus12_plus20(self):
        ids=recipe['expected_test_ids'];self.assertEqual(len(ids),len(set(ids)));self.assertEqual(len(ids),195)
        self.assertEqual(sum(v.startswith('AxoneArborTrainingCohortCheck.')for v in ids),15)
        self.assertEqual(sum(v.startswith('AxoneArborFeedbackCohortCheck.')for v in ids),23)
        self.assertEqual(sum(v.startswith('AxonePrivateMutationManagedCheck.')for v in ids),8)
        self.assertEqual(sum(v.startswith('AxonePrivateMutationLocalCheck.')for v in ids),2)
        self.assertEqual(sum(v.startswith('AxonePrivatePeerContinuationCheck.')for v in ids),12)
        self.assertEqual(sum(v.startswith('AxoneArborInterleavedTrainingCheck.')for v in ids),20)
        c.validate(recipe,SDK)
    def test_gate_selects_the_whole_real_inventory(self):
        self.assertEqual(g.declared_tests(recipe,'','all'),recipe['expected_test_ids'])
        bad=copy.deepcopy(recipe);bad['expected_test_ids'][-1]=bad['expected_test_ids'][0]
        with self.assertRaises(RuntimeError):g.declared_tests(bad,'','all')
    def test_case_substitution_and_removal_are_rejected(self):
        for missing in(False,True):
            with self.subTest(missing=missing):
                bad=copy.deepcopy(recipe)
                if missing:bad['expected_test_ids'].pop()
                else:bad['expected_test_ids'][-1]='AxoneArborFeedbackCohortCheck.Invented'
                with self.assertRaises(ValueError):c.validate(bad,SDK)
    def test_scientific_and_implementation_claims_cannot_be_promoted(self):
        for field in('shared_plasticity_implemented','full_P8_completed'):
            with self.subTest(field=field):
                bad=copy.deepcopy(recipe);bad[field]=True
                with self.assertRaises(ValueError):c.validate(bad,SDK)
        for field in('interleaved_physical_coordinator_implemented','joint_final_barrier_orchestration_implemented'):
            bad=copy.deepcopy(recipe);bad[field]=False
            with self.subTest(field=field),self.assertRaises(ValueError):c.validate(bad,SDK)
    def test_source_record_change_is_rejected(self):
        bad=copy.deepcopy(recipe);bad['source_records'][0]['canonical_lf_sha256']='f'*64
        with self.assertRaises(ValueError):c.validate(bad,SDK)
    def test_changed_budget_or_compiled_revision_is_rejected(self):
        for field,value in(('maximum_expected_primary_bytes',2*1024**3),('maximum_memory_bytes',1024**3),('compiled_root_commit','0'*40)):
            with self.subTest(field=field):
                bad=copy.deepcopy(recipe);bad[field]=value
                with self.assertRaises(ValueError):c.validate(bad,SDK)
    def test_actual_git_published_tools_are_bound_separately(self):
        proof=c.admit_source(recipe,SDK,TOOLS/'Run-Server15NativeGate.py')
        self.assertEqual(proof['compiled_root_commit'],c.COMPILED_ROOT)
        self.assertEqual(proof['metadata_tools']['root_commit'],declaration['root_commit'])
        self.assertNotEqual(proof['compiled_root_commit'],proof['metadata_tools']['root_commit'])
    def test_fake_tool_digest_cannot_authorize_the_real_tool(self):
        bad=copy.deepcopy(recipe);bad['metadata_tools']['records'][0]['canonical_lf_sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'metadata_tool_changed'):c.admit_source(bad,SDK,TOOLS/'Run-Server15NativeGate.py')
    def test_self_consistent_modified_tool_is_not_a_published_capability(self):
        scratch=Path.cwd()/'changed-tools';scratch.mkdir()
        for n in c.TOOLS:
            raw=(OUT/'source'/n).read_bytes()
            if n.endswith('Run-Server15NativeGate.py'):raw+=b'\n# intentionally modified transport\n'
            (scratch/Path(n).name).write_bytes(raw)
        changed=dict(root_commit=declaration['root_commit'],records=[dict(c.source_record(scratch,Path(n).name),workspace_path=n)for n in c.TOOLS])
        bad=c.contract(SDK,changed)
        with self.assertRaisesRegex(ValueError,'metadata_tool_not_published_git_bytes'):c.admit_source(bad,SDK,scratch/'Run-Server15NativeGate.py')
    def test_partial_or_changed_limit_runs_are_rejected_before_native(self):
        arguments=dict(data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data'),runtime=Path.cwd()/'absent-runtime',cache=Path.cwd()/'absent-cache',
            wall_seconds=86400,memory_bytes=8*1024**3,partition='all',case_id=None)
        for changes in(dict(partition='tree'),dict(case_id=recipe['expected_test_ids'][0]),dict(wall_seconds=10),dict(memory_bytes=1024**3)):
            with self.subTest(changes=changes),self.assertRaises(ValueError):
                c.admit_runtime(recipe,SDK,TOOLS/'Run-Server15NativeGate.py',**dict(arguments,**changes))
    def test_live_build_is_refused_without_loading_a_native_process(self):
        original=c.read
        def unfinished(path):
            if Path(path)==c.CONTROL/'interleaved-sdk269-build-owner-03/result.json':return {'finished':False}
            return original(path)
        with patch.object(c,'read',side_effect=unfinished),self.assertRaisesRegex(ValueError,'full_build_not_closed'):
            c.admit_runtime(recipe,SDK,TOOLS/'Run-Server15NativeGate.py',data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data'),
                runtime=Path.cwd()/'absent-runtime',cache=Path.cwd()/'absent-cache',wall_seconds=86400,memory_bytes=8*1024**3,partition='all',case_id=None)
    def test_old115_selection_remains_available(self):
        prior=load('cohort258_prior',SDK/(c.SCRIPTS+'generate_arbor_local_sequence_contract.py'))
        old=prior.contracts(SDK)[prior.FOUNDATIONS]
        self.assertEqual(g.declared_tests(old,'','all'),recipe['expected_test_ids'][:115])
    def test_helper_change_changes_runtime_identity_of_actual_retained_manifest(self):
        from Scripts.StructTrain.TimeLearner.runtime import runtime_content_identity
        path=Path(r'E:\Nmsdk-AxoneTimeLearner-Data\NativeChecks\arbor-local-sequence-foundations-1bbf1e8f-01\runtime.json')
        actual=json.loads(path.read_bytes());before=copy.deepcopy(actual);after=copy.deepcopy(actual)
        admission=c.admit_source(recipe,SDK,TOOLS/'Run-Server15NativeGate.py')
        before['build_flags'].update(c.semantic_flags(admission))
        changed=copy.deepcopy(admission);changed['contract_helper']['sha256']='f'*64
        after['build_flags'].update(c.semantic_flags(changed))
        self.assertNotEqual(runtime_content_identity(before),runtime_content_identity(after))
        self.assertEqual(before['executable'],after['executable'])
        self.assertEqual(before['resolved_libraries'],after['resolved_libraries'])
    def test_real_remaining_auxiliary_enumerations_may_have_different_order(self):
        job=c.read(Path(r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\build-axone-admission-1d437b4b-01\result.json'))
        self.assertEqual(c.remaining_auxiliary_pids(job),sorted(job['descendants_at_main_exit']))
        reversed_job=copy.deepcopy(job)
        reversed_job['job_pids_after_main_signal']=list(reversed(job['descendants_at_main_exit']))
        self.assertEqual(c.remaining_auxiliary_pids(job),c.remaining_auxiliary_pids(reversed_job))
    def test_missing_duplicate_or_malformed_remaining_inventory_is_rejected(self):
        for first,second in [([1,2],[1,3]),([1,2],[1]),([1,1],[1]),([],[]),([True],[1]),(['1'],[1]),([0],[0]),((1,),[1])]:
            with self.subTest(first=first,second=second),self.assertRaisesRegex(ValueError,'auxiliary_inventory'):
                c.remaining_auxiliary_pids(dict(job_pids_after_main_signal=first,descendants_at_main_exit=second))
    def test_real_closed_old153_build_cannot_authorize_new195_binaries(self):
        original=c.read;old=original(CTL/'combined-sdk255-build-owner-01/result.json')
        self.assertTrue(old['finished']);self.assertNotEqual(old['root_commit'],c.COMPILED_ROOT)
        def foreign(path):
            return old if Path(path)==CTL/'interleaved-sdk269-build-owner-03/result.json'else original(path)
        with patch.object(c,'read',side_effect=foreign),self.assertRaisesRegex(ValueError,'build_source_changed'):
            c.admit_runtime(recipe,SDK,TOOLS/'Run-Server15NativeGate.py',data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data'),
                runtime=Path.cwd()/'absent-runtime',cache=Path.cwd()/'absent-cache',
                wall_seconds=86400,memory_bytes=8*1024**3,partition='all',case_id=None)
    def test_old153_inventory_cannot_replace_the_full195_profile(self):
        old=json.loads((CTL/'cohort-foundations260-native-source-01/protocol.json').read_bytes())
        self.assertEqual(len(g.declared_tests(old,'','all')),153)
        bad=copy.deepcopy(recipe);bad['expected_test_ids']=old['expected_test_ids']
        with self.assertRaises(RuntimeError):g.declared_tests(bad,'','all')
        with self.assertRaises(ValueError):c.validate(bad,SDK)
        bad['kind']=old['kind']
        with self.assertRaises(ValueError):c.validate(bad,SDK)
    def test_wrong_compiled_source_is_refused_before_reading_its_source_records(self):
        with self.assertRaisesRegex(ValueError,'wrong_compiled_source'):
            c.admit_source(recipe,Path(r'C:\Projects\nmsdk-axone-sdks\1d437b4b'),TOOLS/'Run-Server15NativeGate.py')

suite=unittest.defaultTestLoader.loadTestsFromTestCase(CohortContract)
result=unittest.TextTestRunner(verbosity=2).run(suite)
proof=dict(kind='axone_interleaved195_source_checks',tests_run=result.testsRun,failures=len(result.failures),errors=len(result.errors),skipped=len(result.skipped),
    complete=result.wasSuccessful()and result.testsRun==20 and not result.skipped,models_executed=False,new_physical_tests_executed=0,
    real_compiled_source_root=c.COMPILED_ROOT,metadata_tools_root=declaration['root_commit'],physical_cases_declared=195)
(Path.cwd()/'checks.json').write_text(json.dumps(proof,indent=2)+'\n')
raise SystemExit(0 if proof['complete']else 1)
