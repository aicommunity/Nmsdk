from tl_remote_api_20261130 import *
s=r'''from pathlib import Path
import hashlib,json,os,shutil,subprocess
B=Path('/media/user/Data/TimeLearnerRefactor');data=Path('/mnt/disk2tb/Nmsdk-StructTrainExpData');marker=json.loads((data/'data.root.json').read_bytes());assert marker['storage_id']=='53aa6baa-14da-4688-b16c-7bbd52b8dae3';names=['stockgen-ns-classic-roundrobin1-m40-20261130','stockgen-ns-classic-geometry2-m40-20261130','stockgen-ns-branch-geometry2-m40-20261130','Gen-Ns-fixed-geometry-eight-native-probes-20261130'];r=[]
for name in names:
 p=B/'readbacks'/name
 if not p.is_dir():continue
 out=subprocess.run(['du','-sb','--',str(p)],capture_output=True,text=True,timeout=30);r.append(dict(path=str(p),apparent_bytes=int(out.stdout.split()[0])if out.returncode==0 else None,terminal=(p/'terminal.json').is_file(),controller=(B/'readbacks'/(name+'-controller')).is_dir()))
arc=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');c=arc/'experiments/2026-11-30/M40-three-GenNs-search-policies-original-Train-primary-20261130.json';verified=arc/'experiments/2026-11-30/M40-three-GenNs-search-policies-independent-replay4-20261130.json';proof=json.loads(verified.read_bytes());print(json.dumps(dict(data_storage_id=marker['storage_id'],data_mount=data.as_posix(),free_data_bytes=shutil.disk_usage(data).free,free_M40_bytes=shutil.disk_usage(B).free,candidates=r,source_archive_exists=c.is_file(),independent_replay_catalogue=proof,active_C_On_not_touched=True,no_transfer_or_deletion_yet=True)))
'''
v=remote('M40-to-disk2tb-retained-data-inventory','17',s,timeout=140);print(json.dumps({k:x for k,x in v.items()if k!='independent_replay_catalogue'}));print('independent checks',v['independent_replay_catalogue'].get('full_primary_data_audits'))
