"""Whole-matrix, raw-evidence and no-replay boundaries; no neuronal models."""
from copy import deepcopy
import json
import os
from pathlib import Path
import sys
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
import run_arbor_growth_matrix as m
import analyze_arbor_growth as reader


class GrowthMatrix(unittest.TestCase):
    def setUp(self):
        base=Path(os.environ['AXONE_GROWTH_DISPATCH_TEST_ROOT']).resolve(strict=True)
        m.need(base.is_relative_to(Path(r'C:\Projects\nmsdk-axone-control')),'test_directory_scope')
        self.root=base/self._testMethodName;self.root.mkdir()
        self.ids=sorted(m.r.design.transfer.ids());self.case=self.ids[0]
        self.index=dict(protocol_id=m.r.PROTOCOL,runtime_execution_allowed=True,
            configurations={v:{} for v in self.ids},bound_condition_ids=self.ids)
        self.accepted={v:dict(case_id=v,raw_readback_verified=True,native_replayed=False,**m.COUNTS) for v in self.ids}
        self.x=SimpleNamespace(data=self.root,source=self.root,seal=None,key='a'*64,identity={},config={'id':self.case})
        (self.root/'Experiments').mkdir();(self.root/'Seals').mkdir();(self.root/'NativeChecks').mkdir()

    def test_01_full_fifty_index_and_all_five_spans(self):
        self.assertEqual(m.whole_index(self.index),self.ids)
        self.assertEqual({int(v.split('_')[0][4:]) for v in self.ids},{25,50,100,200,480})
    def test_02_shortened_index_is_rejected(self):
        self.index['configurations'].pop(self.case)
        with self.assertRaises(ValueError):m.whole_index(self.index)
    def test_03_duplicate_bound_id_is_rejected(self):
        self.index['bound_condition_ids']=self.ids+[self.case]
        with self.assertRaises(ValueError):m.whole_index(self.index)
    def test_04_unknown_bound_case_is_rejected(self):
        self.index['configurations']['unknown']={}
        with self.assertRaises(ValueError):m.whole_index(self.index)
    def test_05_unbound_index_is_rejected(self):
        self.index['runtime_execution_allowed']=False
        with self.assertRaises(ValueError):m.whole_index(self.index)
    def test_06_complete_counts_are_1800_and_14350(self):
        self.assertTrue(m.complete_matrix(self.ids,self.accepted))
        self.assertEqual({k:sum(v[k] for v in self.accepted.values()) for k in m.COUNTS},
            dict(windows=1800,samples=54001800,receiver_windows=14350,receiver_samples=430514350))
    def test_07_one_missing_case_is_incomplete(self):
        self.accepted.pop(self.case);self.assertFalse(m.complete_matrix(self.ids,self.accepted))
    def test_08_wrong_recipient_count_is_rejected(self):
        self.accepted[self.case]['receiver_windows']=286
        with self.assertRaises(ValueError):m.complete_matrix(self.ids,self.accepted)
    def test_09_green_checkpoint_without_raw_is_rejected(self):
        self.accepted[self.case]['raw_readback_verified']=False
        with self.assertRaises(ValueError):m.complete_matrix(self.ids,self.accepted)
    def test_10_native_replay_cannot_complete(self):
        self.accepted[self.case]['native_replayed']=True
        with self.assertRaises(ValueError):m.complete_matrix(self.ids,self.accepted)
    def test_11_fresh_state_is_fresh_without_mutations(self):
        with patch.object(m.r,'CLAIMS',self.root/'claims'):
            self.assertEqual(m.disposition(self.x,'b'*40)['action'],'fresh')
        self.assertFalse((self.root/'claims').exists())
    def test_12_partial_native_without_seal_is_not_replayed(self):
        (self.root/'NativeChecks'/m.d.attempt(self.x.key)).mkdir()
        with patch.object(m.r,'CLAIMS',self.root/'claims'):
            with self.assertRaisesRegex(ValueError,'no_automatic_replay'):m.disposition(self.x,'b'*40)
    def test_13_source_change_cannot_release_permanent_claim(self):
        claims=self.root/'claims';(claims/self.x.key).mkdir(parents=True)
        with patch.object(m.r,'CLAIMS',claims):
            for root in ('b'*40,'c'*40):
                with self.assertRaisesRegex(ValueError,'no_automatic_replay'):m.disposition(self.x,root)
    def test_14_valid_native_missing_reader_is_reader_only(self):
        path=self.root/'Seals'/m.d.attempt(self.x.key)/'pointer.archive.json';path.parent.mkdir();path.write_text('{}')
        with patch.object(m,'native_context',return_value=(path,{})):
            self.assertEqual(m.disposition(self.x,'b'*40)['action'],'reader_only')
    def test_15_failed_original_reader_can_use_real_recovery(self):
        base=m.d.attempt(self.x.key);path=self.root/'Seals'/base/'pointer.archive.json';path.parent.mkdir();path.write_text('{}')
        for n in (1,2):
            q=self.root/'Seals'/(base+f'-analysis-{n:02d}')/'pointer.archive.json';q.parent.mkdir();q.write_text('{}')
        with patch.object(m,'native_context',return_value=(path,{})),patch.object(m,'reader_evidence',
                side_effect=[ValueError('failed original'),self.accepted[self.case]]) as read:
            value=m.disposition(self.x,'b'*40)
        self.assertEqual(value['action'],'reuse');self.assertEqual(len(value['errors']),1);self.assertEqual(read.call_count,2)
    def test_16_comparison_ignores_only_reader_dependencies(self):
        a={'reader_dependencies':{'x':1},'samples':1};b={'reader_dependencies':{'x':2},'samples':1}
        self.assertEqual(m.comparable(a),m.comparable(b));b['samples']=2
        self.assertNotEqual(m.comparable(a),m.comparable(b))
    def owner(self):
        out=self.root/'owner';out.mkdir();entry=self.root/'entry.py';entry.write_text('pass\n');args=['--actual']
        job='Local\\AxoneWorker-00000000-0000-0000-0000-000000000001';limits=dict(flags=0x2208,memory_bytes=1024**3,maximum_processes=16)
        values={'owned-process.json':dict(job_name=job,pid=123,creation_filetime=100,executable='python.exe',suspended_until_limits_applied=True),
            'request.json':dict(job_name=job,entry=dict(path=str(entry),size=entry.stat().st_size,sha256=m.h.sha(entry.read_bytes())),
                memory_bytes=1024**3,maximum_processes=16,maximum_wall_seconds=600,arguments=args,
                working_directory=str(out),python={'path':'python.exe'}),
            'result.json':dict(kind='axone_windows_owned_worker_result',schema_version=1,job_name=job,all_processes_closed=True,
                child_resumed=True,validity='valid',process_times=dict(creation_filetime=100,exit_filetime=200),
                execution='completed',returncode=0,descendants_terminated=False),
            'limits-before-exec.json':limits,'limits-after.json':limits}
        for name,value in values.items():(out/name).write_text(json.dumps(value))
        return out,entry,args
    def test_17_real_closed_owner_shape_is_accepted(self):
        out,entry,args=self.owner();self.assertEqual(m.closed_owner(out,entry,args,1024**3,16,600)['returncode'],0)
    def test_18_changed_applied_limits_are_rejected(self):
        out,entry,args=self.owner();v=m.h.read(out/'limits-after.json');v['maximum_processes']=32
        (out/'limits-after.json').write_text(json.dumps(v))
        with self.assertRaises(ValueError):m.closed_owner(out,entry,args,1024**3,16,600)
    def test_19_changed_entry_bytes_are_rejected(self):
        out,entry,args=self.owner();entry.write_text('changed\n')
        with self.assertRaises(ValueError):m.closed_owner(out,entry,args,1024**3,16,600)
    def test_20_strict_raw_failure_propagates_without_output(self):
        with patch.object(reader.socket,'gethostname',return_value='AQUA3060'),patch.object(reader,'initial_result',return_value={}),\
                patch.object(reader.h,'verified_pointer',side_effect=ValueError('raw mismatch')):
            seal=SimpleNamespace(root_identity=lambda *a:(self.root,None,None))
            with self.assertRaisesRegex(ValueError,'raw mismatch'):reader.readback(self.root,self.root/'pointer',seal)
        self.assertFalse((self.root/'result.json').exists())


if __name__=='__main__':unittest.main()
