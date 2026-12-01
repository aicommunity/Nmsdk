"""Actual service Jobs plus metadata/cache guards; no neuron calculation."""
from copy import deepcopy
from contextlib import redirect_stdout
from types import SimpleNamespace
import io
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import unittest
import uuid

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from main_capacity import DiskCapacity,record
from windows_owned_worker import OwnedWorker
import main_analysis_storage as cache
import main_evaluation_lineage as h

class MainAnalysisStorage(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if socket.gethostname().upper()!='AQUA3060':raise RuntimeError('server15_only')
        cls.root=Path(os.environ['AXONE_MAIN_PIPELINE_TEST_ROOT']).resolve(strict=True)
        cls.commit=os.environ['AXONE_MAIN_PIPELINE_ROOT_COMMIT'];cls.prefix=os.environ['AXONE_MAIN_PIPELINE_DATA_ID']
        cls.seal=h.load('main_analysis_storage_test_seal',Path(__file__).with_name('Seal-Server15Attempt.py'))
        cls.data,cls.marker,_=cls.seal.root_identity(Path(r'E:\Nmsdk-AxoneTimeLearner-Data'),h.ARCHIVE)
        cls.native_path=cls.data/'Seals/canonical-pilot-full-379222ec-01/pointer.archive.json'
        cls.native=h.verified_pointer(cls.data,cls.native_path,cls.seal,True)
        cls.jobs={}
        for mode in ('positive','cancelled'):
            output=cls.root/('job-'+mode)
            arguments=['positive'] if mode=='positive' else ['wait-file','--release',str(cls.root/'never-created')]
            with OwnedWorker(python=sys.executable,entry=Path(__file__).with_name('windows_worker_probe.py'),arguments=arguments,
                output=output,memory_bytes=128*1024**2,maximum_processes=4,maximum_wall_seconds=20) as worker:
                job=worker.wait() if mode=='positive' else worker.cancel()
            if not job['all_processes_closed']:raise RuntimeError('actual_service_job_not_closed')
            cls.jobs[mode]=job

    def setUp(self):
        self.control=self.root/self._testMethodName;self.control.mkdir()
        self.pool=DiskCapacity.create(self.control/'quota',self.data,h.ARCHIVE,self.marker['volume_serial'],32*1024**2)
        ordinal=sorted(n for n in dir(type(self)) if n.startswith('test_')).index(self._testMethodName)
        self.pointers={};self.pointer_paths={}
        for mode,job in self.jobs.items():
            name=self.prefix+f'-{ordinal:02d}-'+mode;folder=self.data/'Experiments'/name;folder.mkdir()
            value={'kind':'axone_main_analysis_quantity_qualification','schema_version':1,'analysis_complete':mode=='positive',
                'models_executed':False,'scope':'reuse of an actual service job for unit file accounting only','closed_worker':job}
            (folder/'result.json').write_text(json.dumps(value,indent=2)+'\n',encoding='utf-8')
            with redirect_stdout(io.StringIO()):
                self.seal.seal(SimpleNamespace(data_root=self.data,archive_id=h.ARCHIVE,attempt=folder,role='analysis',seal_id=name,
                    maximum_bytes=1024**2,maximum_files=4))
                path=self.data/'Seals'/name/'pointer.archive.json'
                self.seal.verify(SimpleNamespace(data_root=self.data,archive_id=h.ARCHIVE,verify_pointer=path,maximum_bytes=1024**2,maximum_files=4))
            self.pointers[mode]=h.read(path);self.pointer_paths[mode]=path
        self.cache=self.data/'Cache/MainTrainingProjection'/self.pointers['positive']['attempt_relative'].rsplit('/',1)[1]
        if self.cache.exists():raise RuntimeError('previous_unit_cache_not_removed')

    def reserve(self,mode='positive',purpose='analysis',suffix=''):
        name=self.pointers[mode]['attempt_relative'].rsplit('/',1)[1]+suffix
        return self.pool.reserve(name,'unit_case',self.commit,1024**2,str(uuid.uuid4()),purpose=purpose)

    def ticket(self,path):return h.read(path)['token']
    def make_cache(self):
        output=h.member(self.data,self.pointers['positive']['attempt_relative'])
        cache.workspace(self.data,self.cache,self.native_path,output)
        (self.cache/'projection.txt').write_text('unit reconstructible metadata only',encoding='utf-8')
    def remove_cache(self):return cache.remove_verified(self.data,self.cache,self.native_path,self.pointer_paths['positive'],self.seal,self.jobs['positive'])
    def tearDown(self):
        if self.cache.exists():
            owner={'kind':'axone_main_training_projection_cache','schema_version':1,'native_pointer':str(self.native_path),
                'native_pointer_sha256':h.sha(self.native_path.read_bytes()),
                'analysis_output':str(h.member(self.data,self.pointers['positive']['attempt_relative'])),
                'reconstructible_from_retained_native':True,'primary_native_data_may_be_removed':False}
            (self.cache/'cache.owner.json').write_text(json.dumps(owner)+'\n',encoding='utf-8');self.remove_cache()

    def test_analysis_ticket_cannot_admit_a_native_job(self):
        path=self.reserve()
        with self.assertRaisesRegex(ValueError,'ticket_mismatch'):
            self.pool.admit(path,case_id='unit_case',root_commit=self.commit,storage_id=h.ARCHIVE,minimum_bytes=1)
    def test_native_ticket_cannot_charge_analysis_outputs(self):
        path=self.reserve(purpose='native')
        with self.assertRaisesRegex(ValueError,'analysis_closure_identity'):
            self.pool.commit_analysis_closed(self.ticket(path),self.pointers['positive'],self.jobs['positive'])
    def test_positive_actual_job_commits_exact_retained_bytes(self):
        path=self.reserve();result=self.pool.commit_analysis_closed(self.ticket(path),self.pointers['positive'],self.jobs['positive'])
        self.assertEqual(result['reserved_bytes'],0);self.assertEqual(result['committed_bytes'],self.pointers['positive']['total_bytes'])
        self.assertFalse(result['native_execution_attested'])
    def test_cancelled_actual_job_also_charges_retained_failure_bytes(self):
        path=self.reserve('cancelled');result=self.pool.commit_analysis_closed(self.ticket(path),self.pointers['cancelled'],self.jobs['cancelled'])
        self.assertFalse(self.pointers['cancelled']['status']['analysis_complete'])
        self.assertEqual(result['committed_bytes'],self.pointers['cancelled']['total_bytes'])
    def test_real_native_pointer_is_not_an_analysis_pointer(self):
        path=self.reserve()
        with self.assertRaisesRegex(ValueError,'analysis_pointer_required'):
            self.pool.commit_analysis_closed(self.ticket(path),self.native,self.jobs['positive'])
    def test_unclosed_worker_cannot_close_a_reservation(self):
        path=self.reserve();job=deepcopy(self.jobs['positive']);job['all_processes_closed']=False
        with self.assertRaisesRegex(ValueError,'closed_analysis_worker_required'):
            self.pool.commit_analysis_closed(self.ticket(path),self.pointers['positive'],job)
    def test_pointer_from_another_attempt_is_rejected(self):
        path=self.reserve(suffix='-other')
        with self.assertRaisesRegex(ValueError,'analysis_closure_identity'):
            self.pool.commit_analysis_closed(self.ticket(path),self.pointers['positive'],self.jobs['positive'])
    def test_duplicate_quantity_commit_is_rejected(self):
        path=self.reserve();token=self.ticket(path);self.pool.commit_analysis_closed(token,self.pointers['positive'],self.jobs['positive'])
        with self.assertRaisesRegex(ValueError,'analysis_ticket_not_active'):
            self.pool.commit_analysis_closed(token,self.pointers['positive'],self.jobs['positive'])
    def test_undeclared_purpose_is_rejected(self):
        with self.assertRaisesRegex(ValueError,'reservation_purpose'):self.reserve(purpose='unknown')
    def test_workspace_cannot_target_primary_data(self):
        with self.assertRaisesRegex(RuntimeError,'fresh_owned_cache_required'):
            cache.workspace(self.data,self.data/'NativeChecks/forbidden-unit-target',self.native_path,
                h.member(self.data,self.pointers['positive']['attempt_relative']))
    def test_workspace_requires_a_fresh_directory(self):
        self.make_cache()
        with self.assertRaisesRegex(RuntimeError,'fresh_owned_cache_required'):
            cache.workspace(self.data,self.cache,self.native_path,h.member(self.data,self.pointers['positive']['attempt_relative']))
    def test_cleanup_requires_closed_worker(self):
        self.make_cache();job=deepcopy(self.jobs['positive']);job['all_processes_closed']=False
        with self.assertRaisesRegex(RuntimeError,'worker_must_be_closed'):
            cache.remove_verified(self.data,self.cache,self.native_path,self.pointer_paths['positive'],self.seal,job)
        self.assertTrue(self.cache.exists())
    def test_changed_cache_owner_is_rejected(self):
        self.make_cache();owner=h.read(self.cache/'cache.owner.json');owner['native_pointer_sha256']='0'*64
        (self.cache/'cache.owner.json').write_text(json.dumps(owner),encoding='utf-8')
        with self.assertRaisesRegex(RuntimeError,'owner_changed'):self.remove_cache()
    def test_verified_cleanup_preserves_the_original_native_archive(self):
        self.make_cache();before=record(self.native_path);result=self.remove_cache()
        self.assertTrue(result['removed']);self.assertFalse(result['primary_native_data_removed']);self.assertEqual(record(self.native_path),before)
    def test_ntfs_junction_is_not_followed_or_deleted_as_primary_data(self):
        self.make_cache();target=self.control/'junction-target';target.mkdir();link=self.cache/'junction'
        q=subprocess.run(['cmd','/c','mklink','/J',str(link),str(target)],capture_output=True,creationflags=0x08000000)
        self.assertEqual(q.returncode,0,q.stderr.decode(errors='replace'));self.assertTrue(link.is_junction())
        try:
            with self.assertRaisesRegex(RuntimeError,'cache_reparse_or_escape'):self.remove_cache()
            self.assertTrue(target.exists())
        finally:
            self.assertTrue(link.resolve(strict=True).is_relative_to(self.control.resolve(strict=True)))
            os.rmdir(link)
    def test_parent_junction_is_rejected_before_creating_any_cache_files(self):
        data=self.control/'plain-metadata-scope';(data/'Cache').mkdir(parents=True)
        output=data/'Experiments/unit';output.mkdir(parents=True);pointer=data/'Seals/plain-file';pointer.parent.mkdir();pointer.write_bytes(b'unit bytes, no native JSON')
        target=self.control/'parent-link-target';target.mkdir();link=data/'Cache/MainTrainingProjection'
        q=subprocess.run(['cmd','/c','mklink','/J',str(link),str(target)],capture_output=True,creationflags=0x08000000)
        self.assertEqual(q.returncode,0,q.stderr.decode(errors='replace'))
        try:
            with self.assertRaisesRegex(RuntimeError,'parent_reparse_path'):cache.workspace(data,link/'unit',pointer,output)
            self.assertFalse((target/'unit').exists())
        finally:
            self.assertTrue(link.resolve(strict=True).is_relative_to(self.control.resolve(strict=True)));os.rmdir(link)

if __name__=='__main__':unittest.main()
