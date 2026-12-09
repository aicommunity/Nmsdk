"""Operational caller counterexamples; no Native, compiler or existing suites."""
import copy
import hashlib
from pathlib import Path, PureWindowsPath
import tempfile
import unittest
from unittest.mock import patch

import p7_control_operational as op
import p7_control_operational_entry as entry
import p7_control_runtime_guard as guard
from Scripts.StructTrain.AxoneTimeLearner.test_p7_control_runtime_guard import fixture,closed_controls,ref,key


def frozen(before):
    raw={name:('qualified fixture '+name+'\n').encode() for name in op.FILES}
    root=PureWindowsPath(before['context']['source_root'])
    refs={name:dict(path=str(root/(op.SCRIPTS+name)),bytes=len(value),sha256=hashlib.sha256(value).hexdigest())
          for name,value in raw.items()}
    def binding(records=refs,actual=raw,trees=op.TREES):
        return op.check_source(before,records,actual_bytes=lambda row:actual[PureWindowsPath(row['path']).name],
            frozen_blob=lambda path:raw[PureWindowsPath(path).name],tree=lambda path:trees[path])
    return refs,raw,binding


def planned():
    spec,io=fixture();before=guard.preflight(spec,io)
    refs,raw,binding=frozen(before)
    python=ref(r'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe',123,'9'*64)
    return spec,io,before,op.plan(before,binding(),python),python


def closed_records(phase,entry_ref,python):
    memory,processes,wall=op.LIMITS[phase]
    job=dict(execution='completed',validity='valid',returncode=0,all_processes_closed=True,descendants_terminated=False,
        job_name='fixture-owned-job',process_times=dict(creation_filetime='123',exit_filetime='124'))
    identity=dict(pid=1,creation_filetime='123',job_name='fixture-owned-job')
    request=dict(job_name='fixture-owned-job',entry=dict(path=entry_ref['path'],size=entry_ref['bytes'],sha256=entry_ref['sha256']),
        python=dict(path=python['path'],size=python['bytes'],sha256=python['sha256']),arguments=['--worker'],
        working_directory=op.phase_paths(phase)['job'],memory_bytes=memory,maximum_processes=processes,maximum_wall_seconds=wall)
    owner=dict(phase=phase,complete=True,finished=True,owned_job=job)
    proof=dict(phase=phase,complete=True,finished=True,scientific_P7_admitted=False)
    return owner,proof,identity,request


def post_fixture():
    spec,io,before,execution_ref,aggregate=closed_controls()
    unused,unused2,binding=frozen(before)
    python=ref(r'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe')
    plan=op.plan(before,binding(),python)
    analysis_ref=ref(plan['original_analysis_pointer'])
    folder='Experiments/'+plan['control_family']+'-aggregate-01'
    io.docs[key(analysis_ref['path'])]=dict(attempt_relative=folder)
    io.docs[key(op.D/folder/'analysis/result.json')]=aggregate
    io.reference=lambda path:ref(path)
    admitted=dict(runtime_execution_authorized=True,live_quantity_registry_rechecked=True,
        source_commit=plan['execution_root'],workers=10,control_analysis_pointer=analysis_ref,
        control_execution_pointer=execution_ref)
    return spec,io,before,plan,admitted


class P7ControlOperationalTests(unittest.TestCase):
    def test_exact_frozen_source_and_both_physical_text_forms_are_preserved(self):
        unused,unused2,before,unused3,unused4=planned();refs,raw,binding=frozen(before)
        first=binding();actual={name:value.replace(b'\n',b'\r\n') for name,value in raw.items()}
        changed={name:dict(row,bytes=len(actual[name]),sha256=hashlib.sha256(actual[name]).hexdigest()) for name,row in refs.items()}
        second=binding(records=changed,actual=actual)
        self.assertNotEqual(first['producers'][op.FILES[0]]['physical_reference'],second['producers'][op.FILES[0]]['physical_reference'])
        self.assertEqual(first['producers'][op.FILES[0]]['canonical_lf_sha256'],second['producers'][op.FILES[0]]['canonical_lf_sha256'])

    def test_frozen_roster_and_actual_hashes_cannot_be_substituted(self):
        unused,unused2,before,unused3,unused4=planned();refs,raw,binding=frozen(before)
        bad=copy.deepcopy(refs);bad.pop(op.FILES[-1])
        with self.assertRaisesRegex(ValueError,'exact_frozen_producers'):binding(records=bad)
        bad=copy.deepcopy(refs);bad[op.FILES[0]]['sha256']='0'*64
        with self.assertRaisesRegex(ValueError,'physical_frozen_producer'):binding(records=bad)

    def test_both_script_trees_are_bound_before_loading_their_modules(self):
        unused,unused2,before,unused3,unused4=planned();refs,raw,binding=frozen(before)
        trees=dict(op.TREES);trees['Scripts/StructTrain/TimeLearner']='0'*40
        with self.assertRaisesRegex(ValueError,'frozen_script_trees'):binding(trees=trees)
        self.assertEqual(entry.TREES,op.TREES)

    def test_semantic_source_change_cannot_hide_behind_text_normalization(self):
        unused,unused2,before,unused3,unused4=planned();refs,raw,binding=frozen(before)
        actual=copy.deepcopy(raw);actual[op.FILES[0]]+=b'# different producer\n'
        changed=copy.deepcopy(refs);changed[op.FILES[0]].update(bytes=len(actual[op.FILES[0]]),sha256=hashlib.sha256(actual[op.FILES[0]]).hexdigest())
        with self.assertRaisesRegex(ValueError,'physical_frozen_producer'):binding(records=changed,actual=actual)

    def test_plan_uses_original_controller_and_standard_aggregate_exactly(self):
        unused,unused2,before,plan,unused3=planned()
        self.assertEqual(plan['phases'],list(op.PHASES))
        self.assertEqual(plan['commands']['control']['entry'],str(PureWindowsPath(before['context']['source_root'])/(op.SCRIPTS+'run_robustness_control_controller.py')))
        self.assertEqual(plan['commands']['aggregate']['arguments'][-2:],['--analysis-number','1'])
        self.assertIn(str(guard.bridge.ARTIFACT_RUNTIME),plan['commands']['control']['arguments'])
        self.assertEqual(plan['control_counts'],dict(serial=1,parallel=10,scientific_primary_replicates=0))
        self.assertFalse(plan['scientific_P7_admitted'])

    def test_foreign_family_or_python_cannot_change_a_published_launch(self):
        unused,unused2,before,plan,python=planned();unused3,unused4,binding=frozen(before)
        bad=copy.deepcopy(before);bad['control_family']='p7wc-'+'a'*8+'-'+'0'*12
        with self.assertRaisesRegex(ValueError,'control_family'):op.plan(bad,binding(),python)
        python['path']=r'C:\Other\python.exe'
        with self.assertRaisesRegex(ValueError,'declared_python'):op.plan(before,binding(),python)

    def test_phase_limits_and_names_agree_with_the_actual_entry(self):
        self.assertEqual(op.LIMITS,entry.LIMITS);self.assertEqual(set(op.PHASES),set(entry.ENTRY))
        for phase in op.PHASES:
            paths=op.phase_paths(phase)
            self.assertEqual(paths['output'],str(op.D/'Reviews'/('p7-bound-control426-'+phase+'-01')))
            self.assertEqual(paths['job'],str(op.C/('p7-bound-control426-'+phase+'-job-01')))

    def test_each_previous_phase_requires_its_original_closed_owned_worker(self):
        unused,unused2,unused3,unused4,python=planned()
        for phase in op.PHASES:
            entry_ref=ref(op.C/entry.ENTRY[phase]);records=closed_records(phase,entry_ref,python)
            self.assertTrue(op.closed_phase(phase,*records,entry=entry_ref,python=python)['complete'])

    def test_previous_phase_cannot_be_live_forced_or_have_another_worker(self):
        unused,unused2,unused3,unused4,python=planned();entry_ref=ref(op.C/entry.ENTRY['preflight'])
        for mode in ('live','forced','identity','arguments','limits'):
            owner,proof,identity,request=closed_records('preflight',entry_ref,python)
            if mode=='live':owner['owned_job']['all_processes_closed']=False
            elif mode=='forced':owner['owned_job']['descendants_terminated']=True
            elif mode=='identity':identity['creation_filetime']='999'
            elif mode=='arguments':request['arguments']=['--worker','--skip-check']
            else:request['maximum_wall_seconds']+=1
            with self.subTest(mode=mode),self.assertRaises(ValueError):
                op.closed_phase('preflight',owner,proof,identity,request,entry=entry_ref,python=python)

    def test_both_frozen_child_commands_bind_their_real_job_requests(self):
        unused,unused2,unused3,plan,python=planned()
        for phase in ('control','aggregate'):
            spec=plan['commands'][phase];owner,unused4,identity,request=closed_records('preflight',spec['entry_reference'],python)
            request.update({name:spec[name] for name in ('arguments','memory_bytes','maximum_processes','maximum_wall_seconds')})
            self.assertTrue(op.child_job(plan,phase,owner['owned_job'],identity,request)['complete'])

    def test_changed_frozen_child_arguments_entry_or_natural_closure_are_rejected(self):
        unused,unused2,unused3,plan,python=planned();spec=plan['commands']['control']
        for mode in ('arguments','entry','closure'):
            owner,unused4,identity,request=closed_records('preflight',spec['entry_reference'],python)
            request.update({name:copy.deepcopy(spec[name]) for name in ('arguments','memory_bytes','maximum_processes','maximum_wall_seconds')})
            if mode=='arguments':request['arguments'][-1]='f'*40
            elif mode=='entry':request['entry']['sha256']='0'*64
            else:owner['owned_job']['returncode']=1
            with self.subTest(mode=mode),self.assertRaises(ValueError):op.child_job(plan,'control',owner['owned_job'],identity,request)

    def test_postflight_calls_full_frozen_verifier_once_before_returning_bound_component(self):
        spec,io,before,plan,admitted=post_fixture();calls=[]
        def verify(*args):calls.append(args);return copy.deepcopy(admitted)
        result=op.after_owned_aggregate(spec,before,plan,io,verify_control=verify)
        self.assertEqual(len(calls),1);self.assertTrue(result['original_owned_aggregate_bound'])
        self.assertEqual(result['runtime_bridge']['actual_control_manifests_read'],11)
        self.assertFalse(result['scientific_P7_admitted']);self.assertFalse(result['original_frozen_scripts_modified'])

    def test_archival_or_reduced_control_admission_cannot_supply_the_callback(self):
        for field,value in (('runtime_execution_authorized',False),('live_quantity_registry_rechecked',False),('workers',9)):
            spec,io,before,plan,admitted=post_fixture();admitted[field]=value
            with self.subTest(field=field),self.assertRaisesRegex(ValueError,'fresh_frozen_control_admission'):
                op.after_owned_aggregate(spec,before,plan,io,verify_control=lambda *_:admitted)

    def test_original_owned_analysis_and_execution_cannot_be_replaced(self):
        spec,io,before,plan,admitted=post_fixture();admitted['control_analysis_pointer']['path']=r'E:\Other\pointer.archive.json'
        with self.assertRaises(ValueError):op.after_owned_aggregate(spec,before,plan,io,verify_control=lambda *_:admitted)
        spec,io,before,plan,admitted=post_fixture();admitted['control_execution_pointer']['path']=r'E:\Other\pointer.archive.json'
        with self.assertRaisesRegex(ValueError,'same_original_execution'):
            op.after_owned_aggregate(spec,before,plan,io,verify_control=lambda *_:admitted)

    def test_callback_failure_is_propagated_without_any_replay_or_summary_fallback(self):
        spec,io,before,plan,unused=post_fixture();calls=[]
        def failed(*args):calls.append(args);raise ValueError('original_full_reader_failed')
        with self.assertRaisesRegex(ValueError,'original_full_reader_failed'):
            op.after_owned_aggregate(spec,before,plan,io,verify_control=failed)
        self.assertEqual(len(calls),1)

    def test_changed_preflight_prevents_even_the_full_reader_from_starting(self):
        spec,io,before,plan,unused=post_fixture();before['complete']=False;calls=[]
        with self.assertRaisesRegex(ValueError,'preflight_changed'):
            op.after_owned_aggregate(spec,before,plan,io,verify_control=lambda *args:calls.append(args))
        self.assertEqual(calls,[])

    def test_actual_entry_json_is_bounded_strict_and_rejects_nonfinite_values(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'input.json'
            for raw in (b'{"v":1,"v":2}',b'{"v":NaN}'):
                path.write_bytes(raw)
                with self.assertRaises((ValueError,AssertionError)):entry.read(path)
            path.write_bytes(b' '*(1024**2+1))
            with self.assertRaises(AssertionError):entry.read(path)

    def test_actual_entry_never_overwrites_a_persisted_phase_record(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'state.json';entry.save(path,dict(value=1));first=path.read_bytes()
            with self.assertRaises(FileExistsError):entry.save(path,dict(value=2))
            self.assertEqual(path.read_bytes(),first)

    def test_source_only_policy_cannot_pass_actual_entry_declaration(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(entry,'C',Path(directory)):
            base=Path(directory);own=base/'own';own.mkdir();path=base/entry.ENTRY['preflight'];path.write_bytes(b'fixture entry')
            policy=dict(kind='axone_bound_P7_control_operational_protocol',schema_version=1,
                source_only=True,runtime_execution_allowed=False)
            entry.save(own/'protocol.json',policy)
            source=dict(entry_record=entry.record(path),workspace_path='fixture.py',root_commit='a'*40,bin_commit='b'*40,
                policy_record=entry.record(own/'protocol.json'),policy_workspace_path='fixture.json',packs=[],files=[])
            entry.save(own/'source.json',source)
            def fake_git(repository,*args):
                if args[0]=='rev-parse':return b'b'*40
                if args[1].endswith(':fixture.py'):return path.read_bytes()
                return (own/'protocol.json').read_bytes()
            with patch.object(entry,'locations',lambda phase:(own,base/'owner',base/'job',base/'out')),patch.object(entry,'git',fake_git):
                with self.assertRaises(AssertionError):entry.declaration('preflight',path)

    def test_actual_permanent_claim_is_exclusive_and_keeps_original_bytes(self):
        with tempfile.TemporaryDirectory() as directory,patch.object(entry,'C',Path(directory)):
            parent=Path(directory)/'p7-bound-control426-claims-v1/fixture'
            plan=dict(permanent_claim_directory=str(parent),control_family='fixture')
            policy=dict(_policy_record=dict(bytes=1,sha256='a'*64))
            first=entry.claim(plan,'control',policy)
            with self.assertRaises(FileExistsError):entry.claim(plan,'control',policy)
            self.assertEqual(entry.record(first['path']),{name:first[name] for name in ('bytes','sha256')})

    def test_preflight_worker_cannot_claim_or_launch_a_frozen_child(self):
        spec,io,before,plan,python=planned();unused,unused2,binding=frozen(before)
        with tempfile.TemporaryDirectory() as directory:
            base=Path(directory);own=base/'own';own.mkdir();(own/'protocol.json').write_bytes(b'{}')
            policy=dict(frozen_script_trees=op.TREES,phase_limits={name:list(value) for name,value in op.LIMITS.items()},
                guard_request=spec,execution_root=before['context']['execution_root'],python=python,
                entry_records={name:ref(op.C/entry.ENTRY[name]) for name in op.PHASES})
            def no_call(*args):raise AssertionError('preflight_started_native_or_claim')
            with patch.object(entry,'locations',lambda phase:(own,base/'owner',base/'job',base/'out')), \
                 patch.object(entry,'declaration',lambda phase,path:(own,dict(root_commit='e'*40),policy,Path(before['context']['source_root']))), \
                 patch.object(entry,'imports',lambda *unused:(op,guard,io)), \
                 patch.object(entry,'qualifications',lambda *unused:None), \
                 patch.object(entry,'source_binding',lambda *unused:binding()), \
                 patch.object(entry,'run_child',no_call),patch.object(entry,'claim',no_call):
                self.assertEqual(entry.worker('preflight',op.C/entry.ENTRY['preflight']),0)
            proof=entry.read(base/'out/verification.json')
            self.assertTrue(proof['complete']);self.assertFalse(proof['scientific_P7_admitted'])


if __name__=='__main__':unittest.main()
