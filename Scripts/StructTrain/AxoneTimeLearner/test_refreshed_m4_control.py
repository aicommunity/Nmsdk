"""Source refresh and compiled-origin refusal rules; execute on .15 only."""
from copy import deepcopy
from pathlib import Path
import socket
import sys
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parent))
from refresh_native_group_control_source import refresh,compiled_equivalence,OWN,PROTOCOL


class RefreshControl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')

    def recipe(self):
        return dict(kind='axone_local_m4_observer_control_contract',protocol_id='P5-local-m4-observer-control-v3',
                    source_records=[dict(workspace_path='Tests/test.cpp',canonical_lf_bytes=1,canonical_lf_sha256='0'*64)],
                    execution_limits=dict(maximum_wall_seconds=3600),expected_test_ids=['unchanged'])

    def test_only_records_change_and_input_stays_immutable(self):
        value=self.recipe();before=deepcopy(value);result=refresh(value,lambda n:b'x\r\n')
        self.assertEqual(value,before)
        self.assertEqual({k:v for k,v in result.items()if k!='source_records'},
                         {k:v for k,v in value.items()if k!='source_records'})
        self.assertEqual(len(result['source_records']),1+len(OWN))
        self.assertTrue(all(r['canonical_lf_bytes']==2 for r in result['source_records']))

    def test_wrong_protocol_refused(self):
        value=self.recipe();value['protocol_id']='other'
        with self.assertRaisesRegex(RuntimeError,'exact_control'):refresh(value,lambda n:b'x')

    def test_duplicate_records_refused(self):
        value=self.recipe();value['source_records']*=2
        with self.assertRaisesRegex(RuntimeError,'unique_records'):refresh(value,lambda n:b'x')

    def test_recursive_protocol_refused(self):
        value=self.recipe();value['source_records'][0]['workspace_path']=PROTOCOL
        with self.assertRaisesRegex(RuntimeError,'unique_records'):refresh(value,lambda n:b'x')

    def test_source_escape_refused(self):
        for name in ('../secret','/secret','\\secret'):
            value=self.recipe();value['source_records'][0]['workspace_path']=name
            with self.assertRaisesRegex(RuntimeError,'relative_source'):refresh(value,lambda n:b'x')

    def test_missing_blob_is_not_dropped(self):
        def missing(name):raise FileNotFoundError(name)
        with self.assertRaises(FileNotFoundError):refresh(self.recipe(),missing)

    def test_only_source_metadata_changes_accepted(self):
        self.assertTrue(compiled_equivalence(['Scripts/runner.py','Docs/report.json','Bin','AGENTS.md'],
            {'Pulse':'same'},{'Pulse':'same'})['compiled_cpp_and_library_sources_unchanged'])

    def test_cpp_and_build_files_anywhere_refused(self):
        for name in ('Tests/model.cpp','Scripts/generated.h','Docs/model.inc','CMakeLists.txt','CMake/toolchain.cmake'):
            with self.assertRaisesRegex(RuntimeError,'compiled_source_changed'):compiled_equivalence([name],{}, {})

    def test_library_tree_change_refused(self):
        with self.assertRaisesRegex(RuntimeError,'production_library_changed'):
            compiled_equivalence([] ,{'Pulse':'new'},{'Pulse':'old'})


if __name__=='__main__':unittest.main()
