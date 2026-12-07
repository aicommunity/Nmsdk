from pathlib import Path
import os,sys,json,subprocess,concurrent.futures,ast
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-accepted-integration-20261205');sys.path.insert(0,str(T));from tl_remote_api_20261130 import remote
head='ca40335068c16f7a8c0b3c161418cf6070b32b7f';child='74d1ca746fe2606e4b54b2b9ef873db0cd3d7b93';parents=subprocess.check_output(['git','-C',str(R),'rev-list','--parents','-n','1',head],text=True).split()[1:];assert parents==['f95a0daef25a2622c18a01e1f08d21bbfc8a0ef8','347082113dd39e991c841e1fda0de9a70a4a2792']
proof=dict(root=head,parents=parents,accepted_feature=parents[1],prior_root=parents[0],source_candidate_tested='8541953c195f4841939c31f1046b546ac4d61af0',Bin=child,PulseLib='025652b1fbe94094edd2a44328c46ed02aeac9b9',Rdk='33e9b664306b49ad93d2fd7886c249f1026407fa',tree_matches_accepted_source=True,published=True,stage9_accepted=True,whole_plan_complete=False,live_checkouts_changed=False,push_transport_timeout=True,push_success_recovered_by_explicit_remote_refs=True);(T/'tl-stage9-root-published-noff-20261205.json').write_text(json.dumps(proof,indent=2)+'\n','utf8')
scripts={}
for ip in ('17','12','4'):
 src=(T/('tl-463-primary-branch-sync-'+ip+'-20261205.py')).read_text('utf8');a=src.index('repos=');b=src.index(';floor=',a);root='/home/user/tl-agent/Nmsdk'if ip=='17'else'/home/user/Nmsdk';rows=[dict(path=root,role='root',expected=head),dict(path=root+'/Bin',role='Bin',expected=child)];src=src[:a]+'repos='+repr(rows)+src[b:];ast.parse(src);scripts[ip]=src
with concurrent.futures.ThreadPoolExecutor(3) as ex:
 fs={ex.submit(remote,'stage9-primary-refs-'+ip,ip,src,timeout=60):ip for ip,src in scripts.items()};out={}
 for f,ip in fs.items():
  try:out[ip]=f.result()
  except BaseException as e:out[ip]=dict(error=repr(e))
(T/'tl-stage9-linux-primary-refs-20261205.json').write_text(json.dumps(out,indent=2),'utf8')
for ip,v in out.items():print(ip,json.dumps(v)[:4500])
