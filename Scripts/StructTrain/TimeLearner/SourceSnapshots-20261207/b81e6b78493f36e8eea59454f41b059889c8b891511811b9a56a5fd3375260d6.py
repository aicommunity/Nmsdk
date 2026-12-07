from tl_remote_api_20261130 import *
import shutil
j='M40-BranchNsPSI25-independent-Soma-LT-gallery4-20261130';D=T/(j+'-controls');D.mkdir();old=T/'M40-ClassicNsGen-independent-Soma-LT-gallery4-20261130-controls';w=(old/'worker.py').read_text('utf8');q=json.loads((old/'request.json').read_bytes());catpath=Path('X:/Nmsdk-StructTrainExpArchive/experiments/2026-11-30/M40-BranchNs-PSI25-Win8-actual-frozen-Test-20261130.json');raw=catpath.read_bytes();cat=json.loads(raw)
replacements={
 'timelearner_archived_ClassicNsGen_frozen_gallery':'timelearner_archived_BranchNsPSI25_frozen_gallery',
 'timelearner_actual_Classic_Ns_Gen_diagnostic_frozen_Test_primary':cat['kind'],
 "cat['expanded_bytes']==1855869758 and cat['members']==6762":"cat['expanded_bytes']==2074966487 and cat['members']==6763",
 "cat['source_Train_outcome']=='budget_exhausted'":"cat['source_Train_outcome']=='invalid_observation'",
 'm40-classicns-gen-frozen':'m40-branchns-psi25-frozen',
 'Classic · Ns · Gen':'Branch · Ns · PSI2.5',
 'Classic Ns Gen':'Branch Ns PSI2.5',
 'Train:budget_exhausted':'Train:invalid_observation',
 "source_Train_outcome='budget_exhausted'":"source_Train_outcome='invalid_observation'"}
for a,b in replacements.items():
 assert a in w,a;w=w.replace(a,b)
w=w.replace("assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']","assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest()==q['worker_sha256']\nassert hashlib.sha256((c/'origin-closure.json').read_bytes()).hexdigest()==q['origin_closure_sha256']")
assert 'Classic'not in w and '6762'not in w;ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');shutil.copyfile(T/'M40-BranchNs-PSI25-closed-audit4-20261130-controls/origin-closure.json',D/'origin-closure.json');q.update(kind='timelearner_archived_BranchNsPSI25_frozen_gallery',job_id=j,unit='timelearner-'+j,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest(),catalogue_relative='experiments/2026-11-30/'+catpath.name,catalogue=dict(size=len(raw),sha256=hashlib.sha256(raw).hexdigest()),origin_closure_sha256=hashlib.sha256((D/'origin-closure.json').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+'\n','utf8');p=T/'tl_remote_api_20261130.py';s=p.read_text('utf8');s=s.replace("'/usr/bin/python3','-B',str(C/'worker.py')],check=True","'/usr/bin/python3','-B',str(C/'worker.py'),str(C/'request.json')],check=True");p.write_text(s,'utf8')
import importlib,tl_remote_api_20261130;importlib.reload(tl_remote_api_20261130);print(tl_remote_api_20261130.control_dispatch('4','/home/user/Nmsdk-experiments',j,D,memory=8*1024**3,wall=11000))
