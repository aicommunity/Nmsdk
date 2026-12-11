import copy
import unittest
from ..model_identity import canonical_model_sha256
from ..recording_policy import wrap_job
from ..recording_source_jobs import CAPABILITY, wrap_source_job, unwrap_source_job, validate_sources


class RecordingSourceJobsTest(unittest.TestCase):
    def job(self):
        value=dict(kind='timelearner_native_evaluation_job',schema_version=1)
        return {**value,'sha256':canonical_model_sha256(value)}

    def sources(self):
        return [dict(container=dict(path='sources/fixture.nmrec',bytes=1,sha256='a'*64),
                     index=dict(path='recording-objects/index.jsonl',bytes=1,sha256='b'*64),
                     maximum_index_bytes=1048576,content_ids=['c'*64])]

    def test_signed_native_and_recorded_jobs_remain_unchanged(self):
        for job in (self.job(),wrap_job(self.job())):
            envelope=wrap_source_job(job,self.sources())
            restored,sources=unwrap_source_job(envelope,[CAPABILITY])
            self.assertEqual(restored,job)
            self.assertEqual(sources,self.sources())
            restored['schema_version']=99
            self.assertNotEqual(restored,envelope['job'])

    def test_missing_capability_changed_signature_and_nested_wrapper_are_rejected(self):
        envelope=wrap_source_job(self.job(),self.sources())
        with self.assertRaisesRegex(ValueError,'capability_required'):unwrap_source_job(envelope,[])
        changed=copy.deepcopy(envelope);changed['recording_sources'][0]['container']['bytes']+=1
        with self.assertRaisesRegex(ValueError,'digest'):unwrap_source_job(changed,[CAPABILITY])
        with self.assertRaisesRegex(ValueError,'inner_kind'):wrap_source_job(envelope,self.sources())

    def test_source_paths_integer_types_and_index_budget_are_checked(self):
        for field,value in (('path','../escape.nmrec'),('path','C:/escape.nmrec'),('bytes',True),('sha256','unknown')):
            sources=self.sources();sources[0]['container'][field]=value
            with self.assertRaises(ValueError):validate_sources(sources)
        sources=self.sources();sources[0]['maximum_index_bytes']=True
        with self.assertRaises(ValueError):validate_sources(sources)
        sources=self.sources();sources[0]['index']['bytes']=2*1048576
        with self.assertRaises(ValueError):validate_sources(sources)

    def test_duplicate_routes_are_rejected_across_and_within_sources(self):
        sources=self.sources();sources.append(copy.deepcopy(sources[0]))
        with self.assertRaises(ValueError):validate_sources(sources)
        sources=self.sources();sources[0]['content_ids']*=2
        with self.assertRaises(ValueError):validate_sources(sources)

    def test_portable_snapshot_preserves_checked_bytes_and_lazy_observations(self):
        import tempfile
        from pathlib import Path
        from .test_recording_proofs import RecordingProofSourceTest
        from ..recording_proofs import ProofContext
        from ..recording_source_jobs import snapshot_sources
        with tempfile.TemporaryDirectory() as name:
            base=Path(name);root=base/'source';root.mkdir()
            legacy,packet,record,index,duration=RecordingProofSourceTest().fixture(root)
            sources=[dict(container=record,index=index,maximum_index_bytes=1048576,
                          content_ids=[packet['samples_ref']['content_id']])]
            original=copy.deepcopy(sources)
            copied=snapshot_sources(root,base/'portable',sources,maximum_bytes=record['bytes'])
            self.assertEqual(sources,original)
            self.assertEqual((base/'portable'/copied[0]['container']['path']).read_bytes(),
                             (root/record['path']).read_bytes())
            with ProofContext(base/'portable',copied) as context:
                self.assertEqual(context.resolve(packet,duration),legacy)
            with self.assertRaisesRegex(ValueError,'destination_exists'):
                snapshot_sources(root,base/'portable',sources,maximum_bytes=record['bytes'])

    def test_snapshot_budget_and_damaged_carrier_refuse_before_a_job_is_published(self):
        import tempfile
        from pathlib import Path
        from .test_recording_proofs import RecordingProofSourceTest
        from ..recording_source_jobs import snapshot_sources
        with tempfile.TemporaryDirectory() as name:
            base=Path(name);root=base/'source';root.mkdir()
            _,packet,record,index,_=RecordingProofSourceTest().fixture(root)
            sources=[dict(container=record,index=index,maximum_index_bytes=1048576,
                          content_ids=[packet['samples_ref']['content_id']])]
            with self.assertRaisesRegex(ValueError,'copy_budget'):
                snapshot_sources(root,base/'budget',sources,maximum_bytes=record['bytes']-1)
            self.assertFalse((base/'budget').exists())
            carrier=root/record['path'];raw=carrier.read_bytes();carrier.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
            with self.assertRaisesRegex(ValueError,'bytes_changed'):
                snapshot_sources(root,base/'damaged',sources,maximum_bytes=record['bytes'])
            self.assertFalse((base/'damaged'/'job.json').exists())

    def test_capture_metadata_is_signed_auxiliary_and_never_a_scientific_verdict(self):
        from ..recording_audit import validate_capture_digest
        from ..recording_policy import _signed
        for recognition in (False,True):
            value=dict(kind='nmsdk_recognition_capture_digest' if recognition else 'nmsdk_probe_capture_digest',
                schema_version=1,encoding='recognition-trials-counted-utf8-binary64-le-v1' if recognition
                else 'trial-u64-time-stimulus-soma-binary64-le-v1',samples=2,trials=1,
                captured_before_text_export=True,sha256_samples='0'*64)
            if not recognition:value['soma_channels']=17
            document=_signed(value)
            self.assertEqual(validate_capture_digest(document,recognition=recognition),document)
            self.assertNotIn('scientific_verdict',document)
            for key,changed in [('samples',-1),('captured_before_text_export',False),
                    ('sha256_samples','x'*64),('schema_version',True)]:
                invalid=_signed(dict(value,**{key:changed}))
                with self.subTest(key=key),self.assertRaises(ValueError):
                    validate_capture_digest(invalid,recognition=recognition)
            with self.assertRaises(ValueError):
                validate_capture_digest(dict(document,samples=3),recognition=recognition)

    def test_input_provenance_binds_a_signed_envelope_without_resolving_its_old_path(self):
        from ..recording_source_jobs import validate_input_provenance, _signed
        envelope=wrap_source_job(self.job(),self.sources())
        body=dict(kind='timelearner_recording_input_context',schema_version=1,
                  source_job_sha256=envelope['sha256'],original_input_path='C:/original/job.json',
                  recording_sources=envelope['recording_sources'])
        document=_signed(body)
        self.assertEqual(validate_input_provenance(document,envelope=envelope),document)
        for field,value in (('schema_version',True),('original_input_path','relative.json'),
                            ('source_job_sha256','b'*64)):
            changed=_signed({**body,field:value})
            with self.assertRaises(ValueError):validate_input_provenance(changed,envelope=envelope)
        changed=copy.deepcopy(document);changed['original_input_path']='/different/job.json'
        with self.assertRaisesRegex(ValueError,'digest'):validate_input_provenance(changed)
