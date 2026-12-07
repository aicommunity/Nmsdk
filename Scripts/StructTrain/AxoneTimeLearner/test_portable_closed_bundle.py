"""Real ZIP corruption fixtures; no model, compiler or source SDK is executed."""
import hashlib
import os
from pathlib import Path
import tempfile
import unittest
import warnings
import zipfile
import portable_closed_bundle as p


def row(raw):return dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def contents():
    d=p.portable;files={name:row(b'x') for name in ('sdk/a','runtime/Test_PulseLib_StorageComponents.exe',
        'runtime/NeuroModelerConsole.ini','compiler/cl.exe','attestation/runtime-template.json')}
    files['attestation/diagnostic-contract.json']=dict(bytes=9793,sha256=d.RECIPE_SHA)
    return dict(kind='axone_portable_readiness21_bundle',schema_version=1,producer_root='a'*40,
        compiled_root=d.ROOT,compiled_pulse=d.PULSE,compiled_bin=d.BIN,source_CPP_namespace_files=618,
        linked_required_inventory=344,targeted_count=21,original_recipe_record=dict(bytes=9793,sha256=d.RECIPE_SHA),
        source_target_path=str(d.SDK),runtime_target_path=str(d.RUNTIME),package_target_path=str(d.PACKAGE),
        models_executed=False,runtime_execution_allowed=False,full_P8_accepted=False,native21_started=False,
        files=files,total_bytes=sum(r['bytes'] for r in files.values()),
        runtime_files={k[8:]:v for k,v in files.items() if k.startswith('runtime/')},runtime_file_count=2)


class ClosedBundle(unittest.TestCase):
    def setUp(self):
        root=Path(os.environ['AXONE_CLOSED_BUNDLE_FIXTURES']).resolve(strict=True)
        self.tmp=tempfile.TemporaryDirectory(dir=root);self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'payload.zip'
        self.files={'sdk/a.txt':row(b'alpha'),'sdk/empty':row(b'')}

    def archive(self,items=None):
        with zipfile.ZipFile(self.path,'w',compression=zipfile.ZIP_DEFLATED) as archive:
            for name,raw in (items if items is not None else [('sdk/a.txt',b'alpha'),('sdk/empty',b'')]):
                archive.writestr(name,raw)

    def test_01_real_deflate_roundtrip_and_empty_member(self):
        self.archive();value=p.verify_zip(self.path,self.files)
        self.assertEqual(value['members'],2);self.assertEqual(value['uncompressed_bytes'],5)
        self.assertTrue(value['all_member_sha256_verified']);self.assertTrue(value['all_crc_reads_completed'])

    def test_02_missing_member(self):
        self.archive([('sdk/a.txt',b'alpha')])
        with self.assertRaises(ValueError):p.verify_zip(self.path,self.files)

    def test_03_extra_member(self):
        self.archive([('sdk/a.txt',b'alpha'),('sdk/empty',b''),('sdk/extra',b'x')])
        with self.assertRaises(ValueError):p.verify_zip(self.path,self.files)

    def test_04_duplicate_zip_names(self):
        with warnings.catch_warnings():
            warnings.simplefilter('ignore');self.archive([('sdk/a.txt',b'alpha'),('sdk/a.txt',b'alpha')])
        with self.assertRaises(ValueError):p.verify_zip(self.path,self.files)

    def test_05_same_length_changed_payload(self):
        self.archive([('sdk/a.txt',b'bravo'),('sdk/empty',b'')])
        with self.assertRaisesRegex(ValueError,'member_sha256'):p.verify_zip(self.path,self.files)

    def test_06_changed_declared_size(self):
        self.archive();self.files['sdk/a.txt']['bytes']=6
        with self.assertRaises(ValueError):p.verify_zip(self.path,self.files)

    def test_07_malformed_digest(self):
        self.archive();self.files['sdk/a.txt']['sha256']='bad'
        with self.assertRaises(ValueError):p.verify_zip(self.path,self.files)

    def test_08_windows_case_alias(self):
        self.archive()
        with self.assertRaises(ValueError):p.verify_zip(self.path,{'sdk/a':row(b'a'),'sdk/A':row(b'b')})

    def test_09_path_escape(self):
        self.archive()
        with self.assertRaises(ValueError):p.verify_zip(self.path,{'sdk/../escape':row(b'x')})

    def test_10_declared_expansion_budget(self):
        self.archive()
        with self.assertRaises(ValueError):p.verify_zip(self.path,self.files,maximum_bytes=4)

    def test_11_truncated_archive(self):
        self.archive();self.path.write_bytes(self.path.read_bytes()[:-20])
        with self.assertRaises(zipfile.BadZipFile):p.verify_zip(self.path,self.files)

    def index(self,writer='b'*40):
        ref=dict(path='fixture/owner',**row(b'closed negative'))
        return p.recovered_index(contents(),row(b'contents'),row(b'zip'),writer_root=writer,
            original_owner=ref,forensic_proof=dict(ref,path='fixture/full-hash-proof'))

    def test_12_new_index_writer_is_distinct_from_payload_producer(self):
        value=self.index();self.assertEqual(value['schema_version'],2)
        self.assertEqual(value['producer_root'],'b'*40);self.assertEqual(value['payload_producer_root'],'a'*40)
        self.assertFalse(value['recovery']['original_preparation_complete'])
        self.assertFalse(value['recovery']['original_failure_reclassified'])
        self.assertFalse(value['native21_started']);self.assertFalse(value['full_P8_accepted'])

    def test_13_cannot_relabel_failed_producer_as_new_verifier(self):
        for writer in ('a'*40,'not-a-commit'):
            with self.assertRaises(ValueError):self.index(writer)

    def test_14_namespace_failure_keeps_exact_changed_signature(self):
        before={'sdk/a':(5,100),'sdk/b':(1,200)};after={'sdk/a':(5,101),'sdk/c':(2,300)}
        value=p.namespace_delta(before,after)
        self.assertEqual(value,dict(added=['sdk/c'],missing=['sdk/b'],
            changed=[dict(path='sdk/a',before=(5,100),after=(5,101))]))


if __name__=='__main__':unittest.main()
