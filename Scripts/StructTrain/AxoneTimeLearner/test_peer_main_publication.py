"""Publication receipts and permanent identities; no Native evidence is synthesized."""
import copy,json,sys,unittest
from pathlib import Path
sys.dont_write_bytecode=True;sys.path.insert(0,str(Path(__file__).resolve().parent))
import peer_main_evaluation as p
import peer_main_publication as pub
SDK=Path(r'C:\Projects\nmsdk-axone-sdks\b80d969b');CTL=Path(r'C:\Projects\nmsdk-axone-control')
def read(path):return json.loads(Path(path).read_bytes())
class ActualPublicationInputs(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original=read(SDK/(p.BASE+'P6/main-matrix-26x10-v1/plan.json'))
        cls.review=read(CTL/'main-p6-timeout-technical-review-225-01/technical-review.json');cls.first=cls.original['groups'][0]['condition_ids']
    def test_exact_original_group_on_each_real_host(self):
        for node in p.NODES:self.assertEqual(pub.group_identity(self.original,1,node)['condition_ids'],self.original['groups'][1]['condition_ids'])
    def test_original_first_group_cannot_be_published(self):
        with self.assertRaises(ValueError):pub.group_identity(self.original,0,'AQUA3060')
    def test_unknown_node_cannot_be_published(self):
        with self.assertRaises(ValueError):pub.group_identity(self.original,1,'other')
    def test_exact_case_contract_preserves_train_parent(self):
        group=self.original['groups'][1];case=group['condition_ids'][0]
        record=read(SDK/(p.BASE+'P6/main-axone-evaluation-index.json'))['configurations'][case];original=read(SDK/record['workspace_path'])
        declaration=p.condition(original,record,group,10,self.review,self.first,dict(permanent_claim_exists=False,native_output_exists=False,execution_receipt_exists=False))
        record0=dict(archive_relative='fixture.json',bytes=1,sha256='a'*64)
        value=pub.make_contract(original,declaration,self.review,self.first,node='MINIPC',producer_root='b'*40,
            producer_records=[dict(workspace_path='Scripts/StructTrain/AxoneTimeLearner/'+n,canonical_lf_bytes=1,canonical_lf_sha256='c'*64)for n in p.PRODUCERS],
            metadata=record0,numerical=record0,claim=record0,ticket=record0,execution_declaration=record0,technical_review=record0,handoff=record0,fingerprint='d'*64)
        self.assertEqual(value['training_binding'],original['training_binding']);self.assertEqual(value['execution_limits']['maximum_wall_seconds'],86400)

class PublicationReceipt(unittest.TestCase):
    def setUp(self):
        self.index=dict(group_ordinal=1,execution_node='MINIPC',producer_root_commit='a'*40,
            contracts=[dict(filename=f'{i:03d}.json',bytes=1,sha256='b'*64)for i in range(10)])
        self.record=dict(bytes=10,sha256='c'*64)
        self.receipt=dict(kind='axone_peer_main_configuration_git_publication',schema_version=1,complete=True,models_executed=False,
            group_ordinal=1,execution_node='MINIPC',producer_root_commit='a'*40,bin_commit='d'*40,index_record=self.record,
            verified_configuration_count=11,configuration_records={r['filename']:{k:r[k]for k in('bytes','sha256')}for r in self.index['contracts']})
    def check(self):p.publication_valid(self.receipt,self.index,self.record)
    def test_exact_receipt_shape(self):self.check()
    def test_missing_receipt_has_no_admission(self):
        with self.assertRaises(ValueError):p.publication_valid({},self.index,self.record)
    def test_other_bin_reference_not_a_commit(self):
        self.receipt['bin_commit']='branch-name'
        with self.assertRaises(ValueError):self.check()
    def test_other_node(self):
        self.receipt['execution_node']='AQUA3060'
        with self.assertRaises(ValueError):self.check()
    def test_other_producer(self):
        self.receipt['producer_root_commit']='0'*40
        with self.assertRaises(ValueError):self.check()
    def test_omitted_configuration(self):
        self.receipt['configuration_records'].pop('009.json')
        with self.assertRaises(ValueError):self.check()
    def test_changed_configuration_bytes(self):
        self.receipt['configuration_records']['009.json']['sha256']='f'*64
        with self.assertRaises(ValueError):self.check()
    def test_other_index_hash(self):
        self.receipt['index_record']=dict(self.record,sha256='e'*64)
        with self.assertRaises(ValueError):self.check()
    def test_count_does_not_replace_exact_inventory(self):
        self.receipt['verified_configuration_count']=10
        with self.assertRaises(ValueError):self.check()

if __name__=='__main__':unittest.main()
