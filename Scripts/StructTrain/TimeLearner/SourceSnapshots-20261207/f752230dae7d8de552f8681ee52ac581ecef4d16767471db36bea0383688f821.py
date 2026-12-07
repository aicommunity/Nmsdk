from tl_data4_ops_20261206 import *
B=BASE[17];A=B+'/operators/data4-storage-ae918ee33d04-20261206';O=B+'/maintenance/Data4Consolidation-20261206-a1/M40-home-result-pack-a1';H='/home/user/timelearner-refactor'
cfg=dict(host='17',base=B,source_base=H,actor=A,output=O,floor=8*1024**3,output_budget=8*1024**3,result_parents=[H+'/readbacks','/home/user/tl-agent/Nmsdk/Bin/Configs/SpikeSamples/StructTrain'],whole_trees=['/home/user/tl-agent/lib','/home/user/tl-agent/bak_20261025'])
body=(T/'tl_linux_tree_pack_worker_20261206.py').read_text(encoding='utf-8')
body=body.replace('for p in sorted(B.iterdir()):',"for p in sorted(Path(CFG['source_base']).iterdir()):")
body=body.replace("children(B/n)","children(Path(CFG['source_base'])/n)")
body=body.replace("allow_internal_file_aliases=True,maximum_files", "allow_internal_file_aliases=True,preserve_known_links=True,archive_root=Path('/media/user/Data/Nmsdk-StructTrainExpArchive'),maximum_files")
body=body.replace("lease=reg.reserve('Data4-Linux-pack-'", "resources.append(dict(path='/media/user/Data/Nmsdk-StructTrainExpArchive',access='read'))\n  lease=reg.reserve('Data4-Linux-pack-'")
# Source read scope may contain already external archive links. Grant a read
# lease only for the referenced archive, never a write lease or a new ledger.
body=body.replace("+'-20261206-a1-case-'", "+'-20261206-home-a1-case-'")
x=launch(17,A,O,'CFG='+repr(cfg)+'\n'+body,'M40-home-closed-results-consolidation',memory=2*1024**3,wall=86400);save('tl-data4-M40-home-pack-launch-20261206.json',x);print(json.dumps(x))
