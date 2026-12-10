"""Synthetic proof-source contracts; the native CLI fixture is a separate gate."""
import copy
import hashlib
import io
import json
from pathlib import Path
import struct
import tempfile
import unittest
from . import test_recorded_observations as _fixtures
from ..recognition_content_identity import recognition_content_id
from ..recording_proofs import ProofSource
from ..recording_observations import load_recorded_observation, decode_recorded_observation
from ..trace_io import MAX_CHUNK, TraceError, TraceSessionWriter


class RecordingProofSourceTest(unittest.TestCase):
    def fixture(self, root, *, wide=False, bad_context=False, duplicate=False, trial_id="trial"):
        legacy, _ = _fixtures.RecordedObservationTest().fixture(root)
        legacy['trial_id'] = trial_id
        legacy['begin'] = -0.
        legacy['pattern_isi'][0] = -0.
        legacy['stimulus_times'][0] = -0.
        legacy['samples'][0]['time'] = -0.
        legacy['samples'][0]['soma'][0] = -0.
        if wide:
            # Deliberately invalid physical metadata, used only to force tiled
            # raw storage within a bounded JSON footer. Never score this case.
            legacy.update(stimulus_times=[-0.]*140000, complete=False, valid=False, censored=True, reason='codec_fixture')
            legacy.pop('relative_stimulus_times')
        duration=.001
        content=recognition_content_id(legacy,duration)
        portable=dict(kind='nmsdk_recorded_recognition_samples',schema_version=2,content_id=content)
        path=root/'explicit-source.nmrec'
        with path.open('xb') as data:
            writer=TraceSessionWriter(data,dict(codec_fixture=True))
            stream=writer.register_stream([dict(name=n,units='raw',source='fixture') for n in ('stimulus','soma0','soma1','lt_output')])
            local=dict(kind='nmsdk_recorded_recognition_samples',schema_version=1,container='recording.nmrec',stream=stream,
                       trial=1,channels=2,offset=writer.writer.offset,sequence=writer.writer.sequence,preceding_raw_bytes=writer.writer.raw_bytes)
            writer.begin_trial(stream,dict(trial_id=legacy['trial_id']),model_revision=legacy['model_before'])
            packet={k:v for k,v in legacy.items() if k!='samples'}
            packet.update(schema_version=3,source_observation_schema=1,sample_count=len(legacy['samples']),samples_ref=local)
            for sample in legacy['samples']:
                writer.append_event(stream,dict(kind='raw_event_histories',time=sample['time'],
                    stimulus_history=sample['stimulus_history'],spike_history=sample['spike_history']))
                writer.append_sample(stream,sample['time'],[sample['stimulus'],*sample['soma'],sample['lt_output']])
            writer.end_observation(stream,complete=legacy['complete'],valid=legacy['valid'],reason=legacy['reason'],packet=packet)
            context_stream=writer.register_stream([dict(name='recognition_raw_context',units='bytes',source='fixture')],value_type='int32')
            identity=dict(kind='recognition_raw_context',content_id=content,model_revision_sha256=legacy['model_before'])
            position=dict(offset=writer.writer.offset,sequence=writer.writer.sequence,preceding_raw_bytes=writer.writer.raw_bytes)
            writer.begin_trial(context_stream,identity,model_revision=legacy['model_before'])
            raw=struct.pack('<8sQQQQ5d',b'NMRCTX01',len(legacy['pattern_isi']),1,len(legacy['stimulus_times']),len(legacy['spike_times']),
                            duration,legacy['begin'],legacy['end'],legacy['closed_at'],legacy['frequency_hz'])
            raw+=b''.join(struct.pack('<d',v) for key in ('pattern_isi','stimulus_times','spike_times') for v in legacy[key])
            if bad_context:raw=raw[:40]+struct.pack('<d',.5)+raw[48:]
            context=dict(kind='nmsdk_recorded_raw_context',schema_version=1,stream=context_stream,trial=writer.trials,
                         bytes=len(raw),identity=identity,**position)
            for offset in range(0,len(raw),MAX_CHUNK-16):
                writer.writer.append(6,struct.pack('<QQ',offset,len(raw))+raw[offset:offset+MAX_CHUNK-16],
                    stream=context_stream,trial=writer.trials,schema=context_stream,revision=writer.active[context_stream]['revision'])
            writer.end_observation(context_stream,complete=True,valid=True,reason='raw_context_stored')
            entry=dict(content_id=content,samples=local,raw_context=context,lt_segments=0)
            raw_index=(json.dumps(dict(kind='nmsdk_session_recognition_objects',schema_version=1))+'\n'+json.dumps(entry)+'\n')
            if duplicate:raw_index+=json.dumps(entry)+'\n'
            raw_index=raw_index.encode('utf-8')
            index=dict(path='recording-objects/index.jsonl',bytes=len(raw_index),sha256=hashlib.sha256(raw_index).hexdigest())
            writer.append_member(index['path'],io.BytesIO(raw_index),len(raw_index),index['sha256'],'recognition_objects')
            writer.end_run(dict(execution='completed'))
        record=dict(path=path.name,bytes=path.stat().st_size,sha256=hashlib.sha256(path.read_bytes()).hexdigest())
        packet['samples_ref']=portable
        # Exercise the normalization done by real JSON transport.
        packet=json.loads(json.dumps(packet).replace('-0.0','0.0'))
        return legacy,packet,record,index,duration

    def test_explicit_source_restores_bits_and_streams_without_default_filename_guess(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);legacy,packet,record,index,duration=self.fixture(root)
            path=root/'portable.json';path.write_text(json.dumps(packet),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'proof_source_required'):
                load_recorded_observation(path)
            with ProofSource(root,record,index,maximum_index_bytes=1048576) as source:
                restored=load_recorded_observation(path,proof_source=source,request_duration=duration)
                self.assertEqual(restored,legacy)
                self.assertEqual(decode_recorded_observation(packet,proof_source=source,request_duration=duration),legacy)
                for value in (restored['begin'],restored['pattern_isi'][0],restored['stimulus_times'][0],restored['samples'][0]['time']):
                    self.assertEqual(struct.pack('<d',value),struct.pack('<d',-0.))
                self.assertLessEqual(len(restored['samples'].cache),2)
                self.assertEqual(recognition_content_id(restored,duration),packet['samples_ref']['content_id'])

    def test_wide_raw_context_spans_parts_without_claiming_physical_validity(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);legacy,packet,record,index,duration=self.fixture(root,wide=True)
            with ProofSource(root,record,index,maximum_index_bytes=1048576) as source:
                restored=source.resolve(packet,duration)
                self.assertFalse(restored['valid'])
                self.assertEqual(len(restored['stimulus_times']),140000)
                self.assertEqual(recognition_content_id(restored,duration),packet['samples_ref']['content_id'])

    def test_unknown_content_and_changed_metadata_are_rejected(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);_,packet,record,index,duration=self.fixture(root)
            with ProofSource(root,record,index,maximum_index_bytes=1048576) as source:
                changed=copy.deepcopy(packet);changed['samples_ref']['content_id']='b'*64
                with self.assertRaises(TraceError):source.resolve(changed,duration)
                changed=copy.deepcopy(packet);changed['reason']='changed'
                with self.assertRaises(TraceError):source.resolve(changed,duration)
                for count in (True,packet['maximum_samples']+1):
                    changed=copy.deepcopy(packet);changed['sample_count']=count
                    with self.assertRaises(TraceError):source.resolve(changed,duration)

    def test_signed_context_cannot_change_independently_declared_duration(self):
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);_,packet,record,index,duration=self.fixture(root,bad_context=True)
            with ProofSource(root,record,index,maximum_index_bytes=1048576) as source:
                with self.assertRaisesRegex(TraceError,'semantics_changed'):source.resolve(packet,duration)

    def test_whole_source_sha_index_budget_and_duplicate_objects_are_checked(self):
        for mode in ('sha','budget','duplicate'):
            with self.subTest(mode=mode),tempfile.TemporaryDirectory() as name:
                root=Path(name);_,_,record,index,_=self.fixture(root,duplicate=mode=='duplicate')
                if mode=='sha':record['sha256']='b'*64
                with self.assertRaises(TraceError):
                    ProofSource(root,record,index,maximum_index_bytes=1 if mode=='budget' else 1048576)

    def test_explicit_shared_artifact_resolver_keeps_its_owner_and_exact_source_binding(self):
        from ..artifact_ref import ArtifactResolver
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            legacy, packet, record, index, duration = self.fixture(root)
            resolver = ArtifactResolver(root, [record])
            try:
                with ProofSource(root, record, index, maximum_index_bytes=1048576, artifact_resolver=resolver) as source:
                    self.assertIs(source.resolver, resolver)
                    self.assertEqual(source.resolve(packet, duration), legacy)
                reference = resolver.reference_for(index['path'], record['path'])
                self.assertEqual(reference['sha256'], index['sha256'])
                changed = {**record, 'sha256': 'b'*64}
                with self.assertRaisesRegex(ValueError, 'shared_resolver_binding_changed'):
                    ProofSource(root, changed, index, maximum_index_bytes=1048576, artifact_resolver=resolver)
                self.assertEqual(resolver.reference_for(index['path'], record['path']), reference)
            finally:
                resolver.close()

    def test_job_scope_uses_only_declared_index_and_reuses_container_verification(self):
        import shutil
        from ..artifact_context import artifact_scope
        from ..model_identity import canonical_model_sha256
        from ..recording_proofs import job_proof_source
        with tempfile.TemporaryDirectory() as name:
            root = Path(name)
            with job_proof_source(root) as source:
                self.assertIsNone(source)
            legacy, packet, record, index, duration = self.fixture(root)
            shutil.copyfile(root/record['path'], root/'recording.nmrec')
            record = {**record, 'path': 'recording.nmrec'}
            # Storage-only fixture: this intentionally does not attest a native
            # execution, policy audit or scientific outcome.
            (root/'recording-envelope.json').write_text('{}', encoding='utf-8')
            execution = dict(kind='synthetic_codec_fixture', native_execution=False,
                             scientific_verdict=None, artifacts=[record, index])
            execution['sha256'] = canonical_model_sha256(execution)
            (root/'execution.json').write_text(json.dumps(execution), encoding='utf-8')
            with artifact_scope(root) as artifacts:
                with job_proof_source(root) as source:
                    self.assertIs(source.resolver, artifacts.resolver)
                    self.assertEqual(source.resolve(packet, duration), legacy)
                self.assertEqual(artifacts.resolver.reference_for(index['path'], record['path'])['sha256'], index['sha256'])

    def test_explicit_input_output_routing_refuses_ambiguous_and_unknown_ids(self):
        from contextlib import ExitStack
        from ..recording_proofs import _CombinedProofSource, job_proof_source
        with tempfile.TemporaryDirectory() as name, ExitStack() as stack:
            root=Path(name);first=root/'first';second=root/'second';empty=root/'empty'
            first.mkdir();second.mkdir();empty.mkdir()
            a,pa,ra,ia,duration=self.fixture(first,trial_id='first')
            b,pb,rb,ib,_=self.fixture(second,trial_id='second')
            own=stack.enter_context(ProofSource(first,ra,ia,maximum_index_bytes=1048576))
            foreign=stack.enter_context(ProofSource(second,rb,ib,maximum_index_bytes=1048576))
            source=_CombinedProofSource(own,foreign)
            self.assertEqual(source.resolve(pa,duration),a)
            self.assertEqual(source.resolve(pb,duration),b)
            changed=copy.deepcopy(pa);changed['samples_ref']['content_id']='b'*64
            with self.assertRaisesRegex(ValueError,'source_missing'):source.resolve(changed,duration)
            with self.assertRaisesRegex(ValueError,'source_ambiguous'):
                _CombinedProofSource(own,own).resolve(pa,duration)
            with job_proof_source(empty,input_source=foreign) as context:
                self.assertIs(context,foreign)
            self.assertEqual(foreign.resolve(pb,duration),b)

    def test_evaluation_loader_binds_content_rows_to_declared_trial_duration(self):
        from ..recognition_metrics import load_evaluation
        with tempfile.TemporaryDirectory() as name:
            root=Path(name);legacy,packet,record,index,duration=self.fixture(root)
            (root/'trial.json').write_text(json.dumps(packet),encoding='utf-8')
            trial={**{k:legacy[k] for k in ('trial_id','sample_id','label','pattern_hash','reset_policy')},
                   'presentation_index':0,'duration':duration,'observation':'trial.json'}
            design=dict(kind='timelearner_recognition_evaluation_spec',schema_version=1,
                        run_id=legacy['run_id'],model_revision=legacy['model_before'],
                        coverage_policy='per_trial_windows',criterion={},trials=[trial])
            path=root/'evaluation.json';path.write_text(json.dumps(design),encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'proof_source_required'):load_evaluation(path)
            with ProofSource(root,record,index,maximum_index_bytes=1048576) as source:
                spec,observations=load_evaluation(path,proof_source=source)
                self.assertEqual(spec,design)
                self.assertEqual(observations,[legacy])
                trial['duration']*=2
                path.write_text(json.dumps(design),encoding='utf-8')
                with self.assertRaisesRegex(ValueError,'semantics_changed'):
                    load_evaluation(path,proof_source=source)

    def test_explicit_readers_share_one_carrier_without_hiding_foreign_aliases(self):
        from contextlib import ExitStack
        import shutil
        from ..recording_proofs import combine_sources
        with tempfile.TemporaryDirectory() as name, ExitStack() as stack:
            root=Path(name);sources=[];rows=[];descriptors=[]
            for trial in ('first','second','third'):
                directory=root/trial;directory.mkdir()
                legacy,packet,record,index,duration=self.fixture(directory,trial_id=trial)
                source=stack.enter_context(ProofSource(directory,record,index,maximum_index_bytes=1048576))
                sources.append(source);rows.append((legacy,packet,duration));descriptors.append((record,index))
            repeated=stack.enter_context(ProofSource(root/'first',*descriptors[0],maximum_index_bytes=1048576))
            combined=combine_sources(None,sources[0],repeated,*sources[1:])
            for legacy,packet,duration in rows:self.assertEqual(combined.resolve(packet,duration),legacy)
            alias=root/'alias';alias.mkdir();record=sources[0].resolver.records[sources[0].container]
            shutil.copyfile(root/'first'/record['path'],alias/record['path'])
            index=descriptors[0][1]
            other=stack.enter_context(ProofSource(alias,record,index,maximum_index_bytes=1048576))
            with self.assertRaisesRegex(ValueError,'source_ambiguous'):
                combine_sources(combined,other).resolve(rows[0][1],rows[0][2])
