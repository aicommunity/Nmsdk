import hashlib
import json
import unittest
from ..artifact_bundle import verify_packaged_run_closure,verify_packaged_run_inventory
from ..recording_policy import default_policy,legacy_policy,wrap_job,_signed
from ..model_identity import canonical_model_sha256 as sha


class RecordedArchiveInventoryTest(unittest.TestCase):
    def fixture(self,kind='timelearner_native_pipeline_run_manifest',operation='probe',status='verified'):
        # This is an archive-inclusion fixture, not a native execution or wire
        # fixture. The gate must preserve even damaged/unverified source bytes.
        policy=legacy_policy() if status=='legacy_validated' else default_policy()
        job=_signed(dict(kind='timelearner_native_probe_job',schema_version=1,synthetic_archive_inclusion_fixture=True))
        envelope=wrap_job(job,policy)
        files={'run/input/job.json':json.dumps(job).encode(),
               'run/input/recorded-job.json':json.dumps(envelope).encode()}
        recording=dict(effective_policy=policy,envelope_sha256=envelope['sha256'],
            attempt_identity=sha(dict(job_sha256=job['sha256'],recording=policy)),status=status,
            containers=[],indexes=[],samples=None,logical_observations=None,scientific_verdict=None)
        if status in ('verified','legacy_validated'):
            files['run/native/recording-envelope.json']=json.dumps(envelope).encode()
        if status=='verified':
            files.update({'run/native/recording.nmrec':b'opaque source bytes; format audit is separate',
                'run/native/recording.nmrec.index':b'opaque index bytes',
                'run/native/recording-status.json':b'{"role":"opaque at inclusion gate"}'})
            recording.update(samples=0,logical_observations=0)
            for name,key in (('recording.nmrec','containers'),('recording.nmrec.index','indexes')):
                raw=files['run/native/'+name]
                recording[key]=[dict(path=name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())]
        elif status=='recording_invalid':
            recording['diagnostic_reason']='disk_write_failure'
            files['run/native/recording.nmrec']=b'partial damaged source retained verbatim'
        source=None
        if kind!='timelearner_native_pipeline_run_manifest' or operation not in ('train','preflight','probe'):
            source='input/source/state.json';files['run/'+source]=b'{"all_source_bytes":"preserved"}'
        run=dict(kind=kind,schema_version=6,source_package_path=source,job_sha256=job['sha256'],
            process_policy={'opaque_here':True},recording=recording)
        if kind=='timelearner_native_pipeline_run_manifest':run['operation']=operation
        return self.seal(files,run)

    def seal(self,files,run):
        files={k:v for k,v in files.items() if k!='run/run-manifest.json'}
        run=dict(run,artifacts=[dict(path=k.removeprefix('run/'),bytes=len(raw),
            sha256=hashlib.sha256(raw).hexdigest()) for k,raw in files.items()])
        files['run/run-manifest.json']=json.dumps(_signed(run)).encode()
        return files

    def test_recorded_pipeline_calibration_posttune_and_diagnostic_inclusion(self):
        for kind in ('timelearner_native_pipeline_run_manifest','timelearner_calibration_run_manifest','timelearner_post_tune_run_manifest'):
            for operation in ('train','probe','evaluate','diagnostic-evaluate'):
                with self.subTest(kind=kind,operation=operation):
                    files=self.fixture(kind,operation)
                    result=verify_packaged_run_closure(files)
                    records={k:dict(bytes=len(v),sha256=hashlib.sha256(v).hexdigest()) for k,v in files.items()}
                    self.assertEqual(result,verify_packaged_run_inventory(records,{'run/run-manifest.json':files['run/run-manifest.json']}))
                    self.assertIsNone(result['scientific_verdict'])
                    self.assertNotIn('validity',result)

    def test_legacy_and_failed_attempts_preserve_bytes_without_inventing_counters(self):
        for status in ('legacy_validated','unverified','recording_invalid'):
            files=self.fixture(status=status)
            self.assertIsNone(verify_packaged_run_closure(files)['scientific_verdict'])
            run=json.loads(files['run/run-manifest.json']);run['recording']['samples']=0
            with self.subTest(status=status),self.assertRaises(ValueError):
                verify_packaged_run_closure(self.seal(files,run))

    def test_contained_legacy_calibration_and_posttune_schema_two_remain_archivable(self):
        for kind in ('timelearner_calibration_run_manifest','timelearner_post_tune_run_manifest'):
            files=self.fixture(kind,status='legacy_validated');run=json.loads(files['run/run-manifest.json'])
            run['schema_version']=2;run.pop('recording')
            self.assertIsNone(verify_packaged_run_closure(self.seal(files,run))['scientific_verdict'])

    def test_explicit_input_recording_carriers_and_provenance_survive_archive_inclusion(self):
        files=self.fixture();run=json.loads(files['run/run-manifest.json'])
        raw=b'explicit input carrier; the inclusion gate does not decode it'
        ref=dict(path='recording-sources/source.nmrec',bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        run['recording'].update(input_sources=[dict(container=ref,
            index=dict(path='recording-objects/index.jsonl',bytes=1,sha256='b'*64),
            maximum_index_bytes=1048576,content_ids=['c'*64])],source_envelope_sha256='d'*64)
        run['recording']['attempt_identity']=sha(dict(recording_attempt=run['recording']['attempt_identity'],
                                                     source_envelope_sha256='d'*64))
        files['run/input/'+ref['path']]=raw
        files['run/input/recorded-source-job.json']=b'opaque signed input at inclusion gate'
        files['run/native/recording-input.json']=b'opaque provenance at inclusion gate'
        self.assertIsNone(verify_packaged_run_closure(self.seal(files,run))['scientific_verdict'])
        for missing in ('run/input/'+ref['path'],'run/input/recorded-source-job.json','run/native/recording-input.json'):
            changed=dict(files);changed.pop(missing)
            with self.subTest(missing=missing),self.assertRaises(ValueError):
                verify_packaged_run_closure(self.seal(changed,run))

    def test_rehashed_missing_inputs_or_terminal_files_do_not_pass(self):
        for missing in ('input/job.json','input/recorded-job.json','native/recording.nmrec','native/recording.nmrec.index',
                        'native/recording-envelope.json','native/recording-status.json'):
            files=self.fixture();run=json.loads(files['run/run-manifest.json']);files.pop('run/'+missing)
            with self.subTest(missing=missing),self.assertRaises(ValueError):
                verify_packaged_run_closure(self.seal(files,run))

    def test_rehashed_policy_identity_counter_and_member_binding_changes_refuse(self):
        def bad_sha(value):value['containers'][0]['sha256']='0'*64
        changes=[bad_sha,lambda r:r.update(attempt_identity='0'*64),lambda r:r.update(samples=True),
            lambda r:r.update(containers=[None]),lambda r:r.update(status='unknown'),
            lambda r:r['effective_policy'].update(mandatory_trace=False),
            lambda r:r.update(envelope_sha256='invalid'),lambda r:r.update(scientific_verdict=True)]
        for change in changes:
            files=self.fixture();run=json.loads(files['run/run-manifest.json']);change(run['recording'])
            with self.subTest(change=change),self.assertRaises(ValueError):
                verify_packaged_run_closure(self.seal(files,run))


if __name__=='__main__':unittest.main()
