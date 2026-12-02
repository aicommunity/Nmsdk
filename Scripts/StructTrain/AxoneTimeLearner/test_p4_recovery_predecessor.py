"""Exercise actual PS metadata guards; fixtures never admit real execution."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = '41f4f1c4632c520791c84e19d747b8e751b0d879'
PRODUCER = '510ccec28cb7fbec7bc2ae39b91b5077d85a4923'


def fixture():
    launch = dict(kind='axone_P6_frozen_matrix_recovery_launch', schema_version=1,
        root_commit=ROOT, controller_source_commit=PRODUCER, process_id=8016,
        process_creation_utc='2026-12-02T19:06:55.7586040Z',
        control_root_commit='5a7068e2e8954cc627474e32cb85e2cb02e809a8',
        previous_control='lineage-evaluation-v5-matrix-control-01', previous_native_replayed=False,
        output=r'E:\Nmsdk-AxoneTimeLearner-Data\Experiments\local-p6-group-matrix-41f4f1c4-execution-02',
        target_native_parallelism=10, reader_parallelism=1)
    state = dict(kind='axone_lineage_evaluation_recovery_matrix', schema_version=1,
        root_commit=ROOT, controller_source_commit=PRODUCER, process_id=8016,
        new_training=False, finished=False, complete=False, evaluation_matrix_complete=False,
        build_complete=True, target_native_parallelism=10, reader_parallelism=1)
    name = 'Local\\AxoneWorker-00000000-0000-4000-8000-000000000001'
    owned = dict(pid=8016, executable=r'C:\Users\User\AppData\Local\Programs\Python\Python313\python.exe',
        job_name=name, creation_filetime='134407120157586045', suspended_until_limits_applied=True)
    entry = dict(path=r'C:\Projects\nmsdk-axone-control\p6-frozen-matrix-recovery-producers-03\Resume-Server15P6FrozenMatrix.py',
        bytes=9044, sha256='ba1601d1c2c03980a2db778495d50c0a8ddeb6cdcf98f7e5e94b8155f8564f09')
    request = dict(job_name=name, python={'path':owned['executable']},
        entry=dict(path=entry['path'], size=entry['bytes'], sha256=entry['sha256']),
        working_directory=r'E:\Nmsdk-AxoneTimeLearner-Data\Reviews\p6-frozen-matrix-recovery-owner-01',
        memory_bytes=22*1024**3, maximum_processes=64, maximum_wall_seconds=604800,
        arguments=['--producer-commit',PRODUCER])
    job = dict(kind='axone_windows_owned_worker_result', schema_version=1,
        ownership_scope='bound_windows_worker_job', all_processes_closed=True,
        execution='completed', validity='valid', returncode=0, child_resumed=True,
        descendants_terminated=False, loaded_native_files_captured_by_this_wrapper=False,
        job_name=name, process_times={'creation_filetime':owned['creation_filetime'],
            'exit_filetime':'134407120167586045'})
    return dict(launch=launch, state=state, owned=owned, request=request, job=job, entry=entry)


class Predecessor(unittest.TestCase):
    def accepted(self, value, mode='records'):
        with tempfile.TemporaryDirectory() as temporary:
            data = Path(temporary)/'fixture.json';data.write_text(json.dumps(value), encoding='utf-8')
            producer = Path(__file__).with_name('Resume-Server15MainGroupMatrix.ps1')
            command = ("$t=$null;$e=$null;$a=[Management.Automation.Language.Parser]::ParseFile('"+
                str(producer)+"',[ref]$t,[ref]$e);if($e.Count){exit 9};"+
                "foreach($name in @('Test-IntegerValue','Assert-P6PredecessorRecords','Assert-ClosedP6RecoveryOwner')){"+
                "$f=$a.Find({param($n) $n -is [Management.Automation.Language.FunctionDefinitionAst] -and $n.Name -eq $name},$true);"+
                "if(!$f){exit 9};. ([scriptblock]::Create($f.Extent.Text))};"+
                "$v=Get-Content -LiteralPath '"+str(data)+"' -Raw|ConvertFrom-Json;try {"+
                ("Assert-P6PredecessorRecords $v.launch $v.state '"+ROOT+"'" if mode == 'records' else
                 'Assert-ClosedP6RecoveryOwner $v.launch $v.job $v.owned $v.request $v.entry')+
                ';exit 0}catch {$_.Exception.Message|Write-Output;exit 3}')
            result = subprocess.run(['powershell.exe','-NoProfile','-NonInteractive','-Command',command],
                capture_output=True, timeout=30)
            self.assertIn(result.returncode, (0,3), result.stderr.decode(errors='replace'))
            return result.returncode == 0

    def test_01_exact_recovered_records(self):
        self.assertTrue(self.accepted(fixture()))

    def test_02_legacy_launch_is_not_relabelled(self):
        value=fixture();value['launch']['kind']='axone_lineage_evaluation_matrix_launch'
        self.assertFalse(self.accepted(value))

    def test_03_wrong_execution_source(self):
        for side in ('launch','state'):
            value=fixture();value[side]['root_commit']='0'*40
            self.assertFalse(self.accepted(value))

    def test_04_wrong_startup_producer(self):
        for side in ('launch','state'):
            value=fixture();value[side]['controller_source_commit']='0'*40
            self.assertFalse(self.accepted(value))

    def test_05_original_failed_archive_is_not_the_completed_output(self):
        value=fixture();value['launch']['output']=value['launch']['output'][:-2]+'01'
        self.assertFalse(self.accepted(value))

    def test_06_changed_owner_or_replayed_native(self):
        for side,key,changed in [('state','process_id',8017),('launch','process_id',True),
                                 ('launch','previous_native_replayed',True),('launch','previous_control','other')]:
            value=fixture();value[side][key]=changed
            self.assertFalse(self.accepted(value))

    def test_07_changed_parallelism_and_boolean_counts(self):
        for side,key,changed in [('launch','target_native_parallelism',9),('state','target_native_parallelism',11),
                                 ('launch','reader_parallelism',True),('state','reader_parallelism',2)]:
            value=fixture();value[side][key]=changed
            self.assertFalse(self.accepted(value))

    def test_08_wrong_state_kind_schema_or_flags(self):
        for key,changed in [('kind','other'),('schema_version',True),('finished',0),('build_complete',1),('new_training',True)]:
            value=fixture();value['state'][key]=changed
            self.assertFalse(self.accepted(value))

    def test_09_closed_job_accepts_the_actual_kernel_to_CIM_precision(self):
        self.assertTrue(self.accepted(fixture(),'closed'))

    def test_10_unclosed_or_invalid_job(self):
        for key,changed in [('all_processes_closed',False),('execution','running'),('validity','incomplete'),
                            ('descendants_terminated',True),('child_resumed',False)]:
            value=fixture();value['job'][key]=changed
            self.assertFalse(self.accepted(value,'closed'))

    def test_11_nonzero_or_boolean_return_code(self):
        for changed in (1,False):
            value=fixture();value['job']['returncode']=changed
            self.assertFalse(self.accepted(value,'closed'))

    def test_12_another_owner_or_job_name(self):
        for side,key,changed in [('owned','pid',8017),('owned','job_name','other'),('request','job_name','other')]:
            value=fixture();value[side][key]=changed
            self.assertFalse(self.accepted(value,'closed'))

    def test_13_changed_entry_or_forwarded_producer(self):
        value=fixture();value['request']['entry']['sha256']='0'*64
        self.assertFalse(self.accepted(value,'closed'))
        value=fixture();value['request']['arguments'][1]='0'*40
        self.assertFalse(self.accepted(value,'closed'))

    def test_14_changed_memory_process_or_wall_limit(self):
        for key in ('memory_bytes','maximum_processes','maximum_wall_seconds'):
            value=fixture();value['request'][key]-=1
            self.assertFalse(self.accepted(value,'closed'))

    def test_15_changed_creation_or_nonpositive_lifetime(self):
        for side,key,changed in [('owned','creation_filetime','134407120157586055'),
                                 ('job','process_times',{'creation_filetime':'134407120157586045',
                                                        'exit_filetime':'134407120157586045'})]:
            value=fixture();value[side][key]=changed
            self.assertFalse(self.accepted(value,'closed'))

    def test_16_wrapper_does_not_claim_native_DLL_capture_or_another_scope(self):
        for key,changed in [('loaded_native_files_captured_by_this_wrapper',True),
                            ('ownership_scope','native_process')]:
            value=fixture();value['job'][key]=changed
            self.assertFalse(self.accepted(value,'closed'))


if __name__ == '__main__':
    unittest.main()
