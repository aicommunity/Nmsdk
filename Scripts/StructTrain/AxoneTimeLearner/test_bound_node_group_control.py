"""Server-only finite-profile and closed-copy tests; no model admission fixtures."""
from copy import deepcopy
from pathlib import Path
import socket
import sys
import tempfile
import unittest
from unittest.mock import Mock

sys.path.insert(0,str(Path(__file__).resolve().parent))
import bound_node_group_control as c


def example(node='MINIPC'):
    tag=c.NODES[node]
    return dict(kind='axone_bound_runtime_node_group_contract',schema_version=1,execution_node=node,
        compiled_root_commit=c.ROOT,execution_profile=c.PROFILE,models_requested=True,scientific_matrix_executed=False,
        plasticity_enabled=False,runtime_fingerprint=c.FINGERPRINT,producer_root_commit='a'*40,
        serial_native_pointer=dict(archive_relative='Seals/bound-control-0af2f8e0-'+tag+'-01/pointer.archive.json'),
        serial_analysis_pointer=dict(archive_relative='Seals/bound-control-0af2f8e0-'+tag+'-01-analysis-01/pointer.archive.json'),
        expected_test_id=c.TEST,execution_limits=deepcopy(c.LIMITS),producer_records=[dict(workspace_path=c.SCRIPTS+n)for n in c.PRODUCERS],
        slots=[dict(case_id='p'+str(i).zfill(2),attempt_id=c.label(tag,i),configuration=dict(
            workspace_path=c.BASE+'execution/bound-node-group-control-v1/'+tag+'/p'+str(i).zfill(2)+'.json'))for i in range(10)])


class BoundNodeGroupControl(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        cls.control=Path(r'C:\Projects\nmsdk-axone-control')

    def test_exact_profiles_for_two_nodes(self):
        for node in c.NODES:c.validate_group(example(node),node)

    def test_old_runtime_cannot_use_new_profile(self):
        value=example();value['compiled_root_commit']='2afbe2145151b9f11f9a93649ec1d3a34cb1ae77'
        with self.assertRaises(RuntimeError):c.validate_group(value,'MINIPC')

    def test_other_binary_fingerprint_is_rejected(self):
        value=example();value['runtime_fingerprint']='a'*64
        with self.assertRaises(RuntimeError):c.validate_group(value,'MINIPC')

    def test_plasticity_cannot_be_enabled(self):
        value=example();value['plasticity_enabled']=True
        with self.assertRaises(RuntimeError):c.validate_group(value,'MINIPC')

    def test_serial_parity_cannot_come_from_another_node(self):
        value=example();value['serial_analysis_pointer']=example('RYZEN7-5825U')['serial_analysis_pointer']
        with self.assertRaises(RuntimeError):c.validate_group(value,'MINIPC')

    def test_rejects_changed_or_unlisted_node(self):
        for node in ('RYZEN7-5825U','AQUA3060','OTHER'):
            with self.subTest(node=node),self.assertRaises(RuntimeError):c.validate_group(example(),node)

    def test_rejects_arbitrary_test_or_matrix_scope(self):
        for key,value in dict(expected_test_id='Other.Test',models_requested=False,scientific_matrix_executed=True,
            compiled_root_commit='0'*40,execution_profile='other',kind='other').items():
            contract=example();contract[key]=value
            with self.subTest(key=key),self.assertRaises(RuntimeError):c.validate_group(contract,'MINIPC')

    def test_all_resource_limits_are_bound(self):
        for key in c.LIMITS:
            contract=example();contract['execution_limits'][key]+=1
            with self.subTest(key=key),self.assertRaises(RuntimeError):c.validate_group(contract,'MINIPC')

    def test_exact_ten_unique_ordered_slots(self):
        for mutation in ('missing','duplicate','order'):
            contract=example()
            if mutation=='missing':contract['slots'].pop()
            elif mutation=='duplicate':contract['slots'][1]=deepcopy(contract['slots'][0])
            else:contract['slots'].reverse()
            with self.subTest(mutation=mutation),self.assertRaises(RuntimeError):c.validate_group(contract,'MINIPC')

    def test_rejects_configuration_from_another_node(self):
        contract=example();contract['slots'][0]['configuration']=example('RYZEN7-5825U')['slots'][0]['configuration']
        with self.assertRaises(RuntimeError):c.validate_group(contract,'MINIPC')

    def test_exact_producer_inventory(self):
        contract=example();contract['producer_records'].pop()
        with self.assertRaises(RuntimeError):c.validate_group(contract,'MINIPC')

    def test_memory_threshold_contains_all_ten_budgets_and_headroom(self):
        need=c.LIMITS['aggregate_memory_bytes']+c.LIMITS['minimum_free_memory_bytes']
        self.assertFalse(c.enough(dict(available_physical_bytes=need-1)))
        self.assertTrue(c.enough(dict(available_physical_bytes=need)))
        self.assertGreaterEqual(c.LIMITS['aggregate_memory_bytes'],10*c.LIMITS['worker_memory_bytes']+c.LIMITS['coordinator_memory_bytes'])

    def test_disappearing_output_name_is_expected(self):
        path=Mock();path.is_file.return_value=True;path.stat.side_effect=FileNotFoundError()
        root=Mock();root.rglob.return_value=[path];self.assertEqual(c.output_bytes(root),(0,0))

    def test_closed_copy_can_resume_without_replacing_existing_bytes(self):
        with tempfile.TemporaryDirectory(prefix='node-group-copy-',dir=self.control)as name:
            root=Path(name);source=root/'source';target=root/'target';source.mkdir();(source/'one.json').write_bytes(b'{}\n')
            a=c.copy_closed(source,target);b=c.copy_closed(source,target);self.assertEqual(a,b)
            (target/'one.json').write_bytes(b'changed')
            with self.assertRaises(RuntimeError):c.copy_closed(source,target)
            self.assertEqual((target/'one.json').read_bytes(),b'changed')

    def test_legacy_registry_still_rejects_C_without_explicit_scope(self):
        from windows_group_reservation import GroupReservation
        with tempfile.TemporaryDirectory(prefix='node-group-scope-',dir=self.control)as name:
            root=Path(name)
            with self.assertRaises(RuntimeError):GroupReservation.create(root/'registry',root/'host.lock',
                disk_capacity_bytes=1024**2,memory_capacity_bytes=1024**2,coordinator_memory_bytes=1024,
                minimum_free_memory_bytes=1024,minimum_free_disk_bytes=1024,maximum_workers=10)

    def test_explicit_node_control_registry_uses_local_C(self):
        from windows_group_reservation import GroupReservation
        with tempfile.TemporaryDirectory(prefix='node-group-scope-',dir=self.control)as name:
            root=Path(name);registry=GroupReservation.create(root/'registry',root/'host.lock',
                disk_capacity_bytes=1024**2,memory_capacity_bytes=1024**2,coordinator_memory_bytes=1024,
                minimum_free_memory_bytes=1024,minimum_free_disk_bytes=1024,maximum_workers=10,local_control_root=self.control)
            self.assertEqual(registry.maximum_workers,10);self.assertEqual(registry.directory.drive.upper(),'C:')

    def test_explicit_registry_scope_cannot_be_an_arbitrary_directory(self):
        from windows_group_reservation import GroupReservation
        with tempfile.TemporaryDirectory(prefix='node-group-scope-',dir=self.control)as name:
            root=Path(name)
            with self.assertRaises(RuntimeError):GroupReservation.create(root/'registry',root/'host.lock',
                disk_capacity_bytes=1024**2,memory_capacity_bytes=1024**2,coordinator_memory_bytes=1024,
                minimum_free_memory_bytes=1024,minimum_free_disk_bytes=1024,maximum_workers=10,local_control_root=root)


if __name__=='__main__':unittest.main()
