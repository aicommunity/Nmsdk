"""Metadata fixtures only: permanent claims and exact closed-owner admission."""
import hashlib
import importlib.util
import json
from pathlib import Path
import socket
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

spec=importlib.util.spec_from_file_location('v5_binding',Path(__file__).with_name('Bind-Server15P6V5.py'))
binding=importlib.util.module_from_spec(spec);spec.loader.exec_module(binding)


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(value,sort_keys=True)+'\n',encoding='utf-8')


class BindingMetadata(unittest.TestCase):
    def setUp(self):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        self.temporary=tempfile.TemporaryDirectory();self.addCleanup(self.temporary.cleanup)
        self.root=Path(self.temporary.name);self.claims=self.root/'claims';self.claims.mkdir()
        for version in (2,3,4):
            for number in range(10):self.claim(version,number)

    def claim(self,version,number,archive='b'*64):
        identity=dict(protocol_id=f'P6-all-spans-local-m4-evaluation-v{version}',condition_id='span25_case_'+str(number),
            training_native_manifest_sha256='a'*64,training_archive_raw_sha256=archive)
        raw=json.dumps(identity,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
        key=hashlib.sha256(raw).hexdigest();path=self.claims/key/'claim.json'
        write(path,dict(claim_key=key,primary_identity=identity,root_commit_at_dispatch='c'*40,attempt_id='metadata-fixture'))
        return path

    def owner(self,**changes):
        root=self.root/'owner';root.mkdir();owner=dict(root_commit='d'*40,process_id=1234,process_creation_utc='2026-12-02T00:00:00.0000000Z')
        state=dict(root_commit=owner['root_commit'],process_id=owner['process_id'],finished=True,complete=True,build_complete=True,
            declaration_admission_complete=True,actual_ten_worker_control_complete=True,scientific_evaluation_started=False,new_training=False)
        state.update(changes);write(root/'launch.json',owner);write(root/'state.json',state)
        return root,owner,binding.sha(root/'launch.json')

    def test_exact_thirty_claims_are_retained_without_writing(self):
        before={str(p.relative_to(self.claims)):p.read_bytes() for p in self.claims.glob('*/claim.json')}
        result=binding.claims_snapshot(self.claims)
        self.assertEqual(len(result),30)
        self.assertEqual(before,{str(p.relative_to(self.claims)):p.read_bytes() for p in self.claims.glob('*/claim.json')})

    def test_missing_claim_does_not_reduce_the_required_scope(self):
        next(self.claims.glob('*/claim.json')).unlink()
        with self.assertRaisesRegex(RuntimeError,'thirty_claims_required'):binding.claims_snapshot(self.claims)

    def test_v5_dispatch_already_present_is_not_rebound(self):
        self.claim(5,0)
        with self.assertRaisesRegex(RuntimeError,'new_primary_already_claimed'):binding.claims_snapshot(self.claims)

    def test_changed_identity_cannot_keep_its_old_directory_key(self):
        path=next(self.claims.glob('*/claim.json'));value=binding.read(path)
        value['primary_identity']['training_archive_raw_sha256']='e'*64;write(path,value)
        with self.assertRaisesRegex(RuntimeError,'key_changed'):binding.claims_snapshot(self.claims)

    def test_duplicate_case_with_another_parent_is_not_a_thirty_case_snapshot(self):
        self.claim(4,0,'f'*64)
        with self.assertRaisesRegex(RuntimeError,'duplicate_claim'):binding.claims_snapshot(self.claims)

    def test_exact_live_owner_blocks_binding_even_with_complete_state(self):
        root,owner,digest=self.owner()
        with patch.object(binding.subprocess,'run',return_value=SimpleNamespace(stdout=owner['process_creation_utc'].encode())):
            with self.assertRaisesRegex(RuntimeError,'owner_still_live'):binding.predecessor('d'*40,digest,root)

    def test_closed_owner_with_incomplete_controls_is_refused(self):
        root,owner,digest=self.owner(complete=False)
        with patch.object(binding.subprocess,'run',return_value=SimpleNamespace(stdout=b'')):
            with self.assertRaisesRegex(RuntimeError,'closed_controls_required'):binding.predecessor('d'*40,digest,root)

    def test_pid_reuse_does_not_reopen_the_previous_owner(self):
        root,owner,digest=self.owner()
        with patch.object(binding.subprocess,'run',return_value=SimpleNamespace(stdout=b'2026-12-02T01:00:00.0000000Z')):
            self.assertEqual(binding.predecessor('d'*40,digest,root),owner)

    def test_launch_tampering_is_refused_before_owner_query(self):
        root,owner,digest=self.owner();owner['process_id']=5678;write(root/'launch.json',owner)
        with patch.object(binding.subprocess,'run') as query:
            with self.assertRaisesRegex(RuntimeError,'launch_changed'):binding.predecessor('d'*40,digest,root)
            query.assert_not_called()


if __name__=='__main__':unittest.main(verbosity=2)
