from pathlib import Path
import os,sys,json,datetime
sys.dont_write_bytecode=True
b=Path('D:/Projects/TimeLearnerWorker');sys.path.insert(0,str(b/'source-native-closing-admission-fp12'))
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.windows_stopped_recognition_study import _kernel,live
from Scripts.StructTrain.TimeLearner.runtime import file_record
c=b/'controls/branch-fourth-primary-fq47'
def write(p,v):
    with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
log=(c/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log;kmod,k=_kernel();sources={};selected=[]
for role,name in [('t640-reset', 'branch-fourth-t640-reset-win8-fp27'), ('t640-preserve', 'branch-fourth-t640-preserve-win8-fp27'), ('t720-reset', 'branch-fourth-t720-reset-win8-fp27'), ('t720-preserve', 'branch-fourth-t720-preserve-win8-fp27')]:
    root=b/'jobs'/name
    if not(root/'terminal.json').is_file():continue
    owner=json.loads((root/'process/owned-process.json').read_bytes());assert not live(kmod,k,owner)
    process=json.loads((root/'process-result.json').read_bytes());assert process['execution']=='completed'and process['all_processes_closed']and process['returncode']==0 and process['runtime_provenance']=='loaded_files_captured'
    for label,path in [('output',root),('controls',b/'controls'/name),('inputs',b/'jobs'/(name+'-inputs'))]:
        for f in path.rglob('*'):
            assert not f.is_symlink()and not f.is_junction()
            if f.is_file():sources[role+'/'+label+'/'+f.relative_to(path).as_posix()]=f
    selected.append(dict(role=role,job=name,all_native_processes_closed=True))
assert {r['role']for r in selected}=={'t640-reset', 't720-reset', 't640-preserve', 't720-preserve'}
baseline=b/'jobs/branch-a71-native-transfer-repeat-win8-fn66/native/job.json'
sources['baseline-long-reset-job.json']=baseline
reference=b/'controls/branch-fourth-intervention-launch-fp46'
assert not live(kmod,k,dict(json.loads((reference/'owner.json').read_bytes()),executable=sys.executable))
for f in reference.rglob('*'):
    assert not f.is_symlink()and not f.is_junction()
    if f.is_file():sources['intervention-coordinator/'+f.relative_to(reference).as_posix()]=f
write(c/'selection.json',dict(cases=selected,baseline=file_record(baseline),all_selected_native_groups_closed=True,ongoing_intervention_suite_not_restarted_or_modified=True))
sources['selection.json']=c/'selection.json';sources['producer.py']=Path(__file__)
bundle=create_native_bundle(sources,c/'packed',dictionary_bytes=8*1024**2,deduplicate_content=True)
result=dict(kind='timelearner_complete_fourth_history_primary_collection',schema_version=1,cases=selected,members=len(bundle['members']),expanded_bytes=bundle['expanded_bytes'],objects={n:file_record(c/'packed'/n)for n in ['bundle.json','primary.tar.xz']},loaded_file_bytes_retained_in_prior_accepted_catalog='experiments/2026-11-26/Windows8-native-transfer-fn72.json',independent_restoration_pending=True,scientific_verdict=None)
write(c/'producer-result.json',result);print(json.dumps(result))
