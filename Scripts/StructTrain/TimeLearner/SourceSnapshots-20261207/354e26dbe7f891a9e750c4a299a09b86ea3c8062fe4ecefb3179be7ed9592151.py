from tl_data4_ops_20261206 import *
import argparse
p=argparse.ArgumentParser();p.add_argument('attempt',type=int);p.add_argument('--start',type=int,required=True);a=p.parse_args()
s="from pathlib import Path;import ast,json;p=Path('/home/user/Nmsdk-experiments/maintenance/Data4Consolidation-20261206-a1/linux-result-pack-a1/worker.py');print(json.dumps(ast.literal_eval(p.read_text().splitlines()[0].split('=',1)[1])))"
cfg=remote(4,s);cfg.update(actor=BASE[4]+'/maintenance/Data4Consolidation-20261206-source-actors/data4-storage-1d52086108c5-20261206',output=BASE[4]+'/maintenance/Data4Consolidation-20261206-a1/linux-result-pack-a'+str(a.attempt),start_index=a.start)
body=(T/'tl_linux_tree_pack_worker_20261206.py').read_text(encoding='utf8')
body=body.replace("allow_internal_file_aliases=True,maximum_files", "allow_internal_file_aliases=True,preserve_known_links=True,archive_root=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive'),maximum_files")
body=body.replace("lease=reg.reserve('Data4-Linux-pack-'", "resources.append(dict(path='/mnt/disk4tb/Nmsdk-StructTrainExpArchive',access='read'))\n  lease=reg.reserve('Data4-Linux-pack-'")
body=body.replace("write_json_record(O/'plan.json'", "all_cases=list(cases)\noriginal_plan=json.loads((B/'maintenance/Data4Consolidation-20261206-a1/linux-result-pack-a1/plan.json').read_bytes())\nassert all_cases==original_plan['cases'],'source_case_order_or_membership_changed'\ncases=cases[CFG['start_index']:]\nwrite_json_record(O/'plan.json'")
body=body.replace("host=CFG['host'],cases=cases,", "host=CFG['host'],cases=cases,case_start_index=CFG['start_index'],all_cases_count=len(all_cases),")
body=body.replace('done=[];unresolved=[];', 'done=[];unresolved=[];pending=[];')
body=body.replace("if shutil.disk_usage(O).free<CFG['floor']+2*1024**3:raise RuntimeError('minimum_free_before_new_case')", "if shutil.disk_usage(O).free<CFG['floor']+2*1024**3:\n   pending=cases[i:];break")
body=body.replace("if sum(p.stat().st_size for p in O.rglob('*')if p.is_file())>CFG['output_budget']-512*1024**2:raise RuntimeError('owned_output_budget_before_new_case')", "if sum(p.stat().st_size for p in O.rglob('*')if p.is_file())>CFG['output_budget']-512*1024**2:\n   pending=cases[i:];break")
body=body.replace("('explicit_migration','external_or_directory_link','tree_bundle_empty_sources')", "('explicit_migration','external_or_directory_link','tree_bundle_empty_sources','tree_bundle_source_namespace_or_metadata_changed')")
body=body.replace("deferred=unresolved,loose_or_link_entries=deferred,", "deferred=unresolved,pending=pending,case_start_index=CFG['start_index'],loose_or_link_entries=deferred,")
body=body.replace("+'-20261206-a1-case-'", "+'-20261206-resume-a"+str(a.attempt)+"-case-'")
code='CFG='+repr(cfg)+'\n'+body;compile(code,'finite-Linux4-remaining-results','exec');x=launch(4,cfg['actor'],cfg['output'],code,'Data4-Linux4-finite-remaining-results',memory=2*1024**3,wall=86400);save('tl-data4-linux4-remaining-a'+str(a.attempt)+'-launch-20261206.json',x);print(json.dumps(x))
