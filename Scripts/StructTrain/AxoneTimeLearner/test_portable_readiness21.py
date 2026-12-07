"""Artifact-shape fault cases; these fixtures never stand in for neural data."""
import copy
import os
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock
import portable_readiness21 as p


def value():
    row=lambda n:dict(bytes=n,sha256='a'*64)
    files={'sdk/.git/HEAD':row(41),'runtime/Test_PulseLib_StorageComponents.exe':row(10),
        'runtime/NeuroModelerConsole.ini':row(4),'compiler/cl.exe':row(3),
        'attestation/runtime-template.json':row(2),'attestation/diagnostic-contract.json':dict(bytes=9793,sha256=p.RECIPE_SHA)}
    return dict(kind='axone_portable_readiness21_bundle',schema_version=1,producer_root='b'*40,
        compiled_root=p.ROOT,compiled_pulse=p.PULSE,compiled_bin=p.BIN,source_CPP_namespace_files=618,
        linked_required_inventory=344,targeted_count=21,original_recipe_record=dict(bytes=9793,sha256=p.RECIPE_SHA),
        source_target_path=str(p.SDK),runtime_target_path=str(p.RUNTIME),package_target_path=str(p.PACKAGE),
        files=files,total_bytes=sum(r['bytes'] for r in files.values()),
        runtime_files={k[len('runtime/'):]:v for k,v in files.items() if k.startswith('runtime/')},runtime_file_count=2,
        models_executed=False,runtime_execution_allowed=False,native21_started=False,full_P8_accepted=False)


class Contract(unittest.TestCase):
    def test_long_target_preserves_the_original_archive_member_bound(self):
        name='sdk/'+('/'.join(['a'*42]*5))+'/probe.json'
        self.assertGreater(len(str(p.SDK/name[4:])),260)
        self.assertLessEqual(len(name),240)
        self.assertEqual(p.member(name)[0],'sdk')
        for invalid in ('sdk/'+'a'*256,'sdk/'+('/'.join(['a'*60]*4))):
            with self.subTest(path_length=len(invalid)),self.assertRaises(ValueError):p.member(invalid)
    def test_inventory_and_hash_preserve_a_real_long_windows_file(self):
        if os.name!='nt':self.skipTest('actual extended Windows path fixture')
        fixtures=Path(os.environ['AXONE_PORTABLE_FIXTURE_ROOT']).resolve(strict=True)
        root=Path(tempfile.mkdtemp(prefix='readiness21-',dir=fixtures)).resolve(strict=True)
        try:
            name='/'.join(['long-path-fixture-'+str(i)+'x'*35 for i in range(6)])+'/probe.json'
            path=p.io_path(root/name);path.parent.mkdir(parents=True);path.write_bytes(b'actual-long-path-fixture\n')
            self.assertGreater(len(str(root/name)),300)
            actual=p.inventory(root)
            self.assertEqual(set(actual),{name})
            self.assertEqual(actual[name],p.record(path))
        finally:
            self.assertEqual(root.parent,fixtures)
            self.assertTrue(root.name.startswith('readiness21-'))
            shutil.rmtree(p.io_path(root))
    def test_inventory_retains_empty_regular_files(self):
        with tempfile.TemporaryDirectory() as temporary:
            path=Path(temporary)/'empty';path.write_bytes(b'')
            self.assertEqual(p.inventory(temporary)['empty']['bytes'],0)
    def test_inventory_cannot_silently_drop_an_unreadable_entry(self):
        with tempfile.TemporaryDirectory() as temporary:
            entry=mock.Mock();entry.path=str(Path(temporary)/'unreadable')
            entry.is_dir.return_value=False;entry.is_file.return_value=False
            scanned=mock.MagicMock();scanned.__enter__.return_value=iter([entry])
            with mock.patch.object(p.os,'scandir',return_value=scanned),self.assertRaisesRegex(ValueError,'source_entry_kind'):
                p.inventory(temporary)
    def test_exact_shape_is_staging_only(self):self.assertEqual(p.validate(value())['targeted_count'],21)
    def test_path_escape_and_absolute_paths_are_rejected(self):
        for name in ('sdk/../outside','/sdk/a','sdk/C:/a','sdk/a\\b','sdk//a','sdk/./a'):
            with self.subTest(name=name),self.assertRaises(ValueError):p.member(name)
    def test_windows_reserved_and_trailing_aliases_are_rejected(self):
        for name in ('sdk/CON.txt','sdk/a.','sdk/a ','sdk/NUL','runtime/LPT1.dll'):
            with self.subTest(name=name),self.assertRaises(ValueError):p.member(name)
    def test_case_alias_is_not_a_second_file(self):
        v=value();v['files']['runtime/neuromodelerconsole.ini']=copy.deepcopy(v['files']['runtime/NeuroModelerConsole.ini'])
        with self.assertRaises(ValueError):p.validate(v)
    def test_partial_runtime_is_rejected(self):
        v=value();del v['files']['runtime/NeuroModelerConsole.ini']
        with self.assertRaises(ValueError):p.validate(v)
    def test_wrong_compiled_source_or_pulse_is_rejected(self):
        for key in ('compiled_root','compiled_pulse','compiled_bin'):
            v=value();v[key]='f'*40
            with self.subTest(key=key),self.assertRaises(ValueError):p.validate(v)
    def test_original_recipe_cannot_change(self):
        v=value();v['original_recipe_record']['sha256']='0'*64
        with self.assertRaises(ValueError):p.validate(v)
    def test_budget_and_total_must_match(self):
        for amount in (0,True,p.MAX_BYTES+1):
            v=value();v['total_bytes']=amount
            with self.subTest(amount=amount),self.assertRaises(ValueError):p.validate(v)
    def test_staging_cannot_claim_execution_or_full_P8(self):
        for flag in ('models_executed','runtime_execution_allowed','native21_started','full_P8_accepted'):
            v=value();v[flag]=True
            with self.subTest(flag=flag),self.assertRaises(ValueError):p.validate(v)
    def test_destination_cannot_redirect_into_old_sdk(self):
        for key in ('source_target_path','runtime_target_path','package_target_path'):
            v=value();v[key]=r'C:\Projects\nmsdk-axone-sdks\b80d969b'
            with self.subTest(key=key),self.assertRaises(ValueError):p.validate(v)
