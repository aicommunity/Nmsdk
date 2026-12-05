"""Archive role round trips for all44 control identities; no native execution."""
import importlib.util,json,sys,tempfile,unittest
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import qualified_runtime_control as c
import qualified_axone_runtime as q
from test_qualified_runtime_control import fixture
spec=importlib.util.spec_from_file_location('role_roundtrip_seal',Path(__file__).with_name('Seal-Server15Attempt.py'))
seal=importlib.util.module_from_spec(spec);spec.loader.exec_module(seal)

class ArchiveRoles(unittest.TestCase):
    def test_all44_closed_controls_keep_native_role_on_second_read(self):
        count=0
        for profile in q.PROFILES:
            for node in q.PROFILES[profile]['metadata']:
                for role in ['serial']+['p'+str(i).zfill(2)for i in range(10)]:
                    with self.subTest(profile=profile,node=node,role=role),tempfile.TemporaryDirectory(prefix='axone-native-role-')as tmp:
                        folder=Path(tmp);(folder/'native-gate/process').mkdir(parents=True)
                        value=dict(kind='axone_qualified_runtime_physical_control',schema_version=1,runtime_profile=profile,
                            compiled_root_commit=q.PROFILES[profile]['root'],execution_node=node,control_role=role,
                            expected_cases=1,selected_test_id=c.TEST,models_requested=True,models_executed=True,
                            plasticity_enabled=False,scientific_matrix_executed=False,complete=True,native_checks_passed=True,
                            gate=dict(validity='valid',assertion_status='passed'))
                        (folder/'result.json').write_text(json.dumps(value))
                        (folder/'native-gate/process/result.json').write_text(json.dumps(dict(kind='timelearner_windows_process_result',
                            all_processes_closed=True,execution='completed',validity='valid',runtime_provenance='loaded_files_captured',cooperative_capture='completed')))
                        first=seal.terminal(folder,'native');second=seal.terminal(folder,json.loads(json.dumps(first))['role'])
                        self.assertEqual(first,second);self.assertEqual(first['role'],'native');self.assertEqual(first['control_role'],role)
                        self.assertTrue(first['native_checks_passed']);count+=1
        self.assertEqual(count,44)
    def test_parallel_pointer_does_not_require_serial_recovery(self):
        data=Path(r'E:\Nmsdk-AxoneTimeLearner-Data');label='qc-b80d969b-n08-p00-01'
        self.assertEqual(q.control_native_pointer(data,label),data/'Seals'/label/'pointer.archive.json')
    def test_only_the_actual_four_serials_have_recovery_paths(self):
        self.assertEqual(len(q.ROLE_RECOVERY_LABELS),4)
        self.assertTrue(all(x.endswith('-serial-01')for x in q.ROLE_RECOVERY_LABELS))
    def revised(self,role):
        value=fixture(role=role);value.update(reservation_root_commit='7fbf822c4578ddfebb80e93a7cd6ed9d378d5785',
            prestart_recovery=dict(archive_relative='Dispatch/original.json',bytes=1,sha256='a'*64),
            parallel_prestart_recovery=dict(archive_relative='Dispatch/correction.json',bytes=1,sha256='a'*64),metadata_revision='archive-role-v3')
        return value
    def test_v3_cannot_authorize_another_serial(self):
        with self.assertRaisesRegex(ValueError,'only_unstarted_parallel'):c.validate(self.revised('serial'),'AQUA3060')
    def test_v3_parallel_requires_its_finite_prestart_record(self):
        value=self.revised('p00');c.validate(value,'AQUA3060');del value['parallel_prestart_recovery']
        with self.assertRaisesRegex(ValueError,'only_unstarted_parallel'):c.validate(value,'AQUA3060')

if __name__=='__main__':unittest.main()
