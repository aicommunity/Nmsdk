import hashlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from ..recording_policy import _signed,wrap_job
from ..trace_io import TraceSessionWriter


class RecordingPrimaryCasesTest(unittest.TestCase):
    def fixture(self,root,kind,logical=False,corrupt=False,extra=False):
        from ..learned_evidence import load_case as learned
        from ..stopped_evidence import load_case as stopped
        stem='case';prefix=stem+('_state_trial_' if kind=='learned' else '_stopped_trial_')
        package=stem+('_learned_state.json' if kind=='learned' else '_stopped_state.json')
        summary=stem+('_learned_summary.json' if kind=='learned' else '_stopped_summary.json')
        values={package:dict(schema_version=1,routing_fixture=True),summary:{},
                prefix+'1.json':dict(requested_specification=dict(trial_id='first')),
                prefix+('1.nmtrace' if logical else '1.csv'):{}}
        if extra:values[prefix+'unexpected.json']={}
        capture=_signed(dict(kind='nmsdk_probe_capture_digest',schema_version=1,
            encoding='trial-u64-time-stimulus-soma-binary64-le-v1',soma_channels=1,samples=1,trials=1,
            captured_before_text_export=True,sha256_samples='0'*64))
        if corrupt:capture['sha256']='0'*64
        raw={n:json.dumps(v).encode() for n,v in values.items()}
        auxiliary=root/(prefix+'capture.json');auxiliary.write_text(json.dumps(capture),encoding='utf-8')
        if logical:
            job=_signed(dict(kind='timelearner_native_probe_job',schema_version=1))
            (root/'recording-envelope.json').write_text(json.dumps(wrap_job(job)),encoding='utf-8')
            with (root/'recording.nmrec').open('xb') as data:
                writer=TraceSessionWriter(data,dict(routing_fixture=True));records=[]
                for n,v in raw.items():
                    ref=writer.append_member(n,io.BytesIO(v),len(v),hashlib.sha256(v).hexdigest(),'censored')
                    records.append({k:ref[k] for k in ('path','bytes','sha256')})
                writer.end_run(dict(execution='completed'))
            data=root/'recording.nmrec'
            records.extend(dict(path=f.name,bytes=f.stat().st_size,sha256=hashlib.sha256(f.read_bytes()).hexdigest())
                           for f in (data,auxiliary))
            (root/'execution.json').write_text(json.dumps(_signed(dict(artifacts=records))),encoding='utf-8')
        else:
            for n,v in raw.items():(root/n).write_bytes(v)
        return (learned if kind=='learned' else stopped),root/package

    def test_capture_is_auxiliary_for_both_primary_loaders_and_storage_forms(self):
        for kind in ('learned','stopped'):
            for logical in (False,True):
                with self.subTest(kind=kind,logical=logical),tempfile.TemporaryDirectory() as name:
                    load,path=self.fixture(Path(name),kind,logical)
                    _,_,packets,traces=load(path)
                    self.assertEqual(set(packets),{'first'})
                    self.assertEqual(traces['first'].suffix,'.nmtrace' if logical else '.csv')

    def test_bad_reserved_capture_is_rejected_instead_of_silently_ignored(self):
        for kind in ('learned','stopped'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as name:
                load,path=self.fixture(Path(name),kind,corrupt=True)
                with self.assertRaisesRegex(ValueError,'capture_signature'):load(path)

    def test_unrelated_malformed_packets_remain_errors(self):
        for kind in ('learned','stopped'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as name:
                load,path=self.fixture(Path(name),kind,extra=True)
                with self.assertRaises(KeyError):load(path)
