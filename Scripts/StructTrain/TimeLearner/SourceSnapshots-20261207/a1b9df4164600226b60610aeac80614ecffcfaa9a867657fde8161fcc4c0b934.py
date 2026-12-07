from pathlib import Path
import sys,json,hashlib,datetime,os,traceback
sys.dont_write_bytecode=True;actor=Path('/media/user/Data/TimeLearnerRefactor/source-fourth-prefix-analysis-m40-fq9');sys.path.insert(0,str(actor))
from Scripts.StructTrain.TimeLearner.external_archive import store,materialize
from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle
from Scripts.StructTrain.TimeLearner.frozen_fourth_pulse_analysis import analyze
from Scripts.StructTrain.TimeLearner.runtime import file_record
from Scripts.StructTrain.TimeLearner.contained_process import inspect
from Scripts.StructTrain.TimeLearner.operational_diagnostics import permits_positive_audit
nas=Path('/media/user/Data/Nmsdk-StructTrainExpArchive');incoming=nas/'operations/timelearner/Windows8-fourth-primary-transfer-fq14';out=nas/'operations/timelearner/Windows8-fourth-independent-fq18';out.mkdir()
def write(p,v):
    with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
    write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    producer=json.loads((incoming/'producer-result.json').read_bytes());assert producer['members']==351
    objects={}
    for n,r in producer['objects'].items():
        f=incoming/n;assert f.stat().st_size==r['size']and hashlib.sha256(f.read_bytes()).hexdigest()==r['sha256'];objects[n]=store(f,nas);materialize(objects[n],out/'package'/n,nas)
    reader=restore_native_bundle(out/'package/bundle.json',out/'restored');assert reader['archive_members_verified']==351
    restored=out/'restored';accepted=nas/'operations/timelearner/Windows8-success-independent-fn72/restored/evaluation/output/process/loaded-files.json';prior={r['path']:r for r in json.loads(accepted.read_bytes())}
    for row in producer['cases']:
        p=restored/row['role']/'output';process=json.loads((p/'process-result.json').read_bytes());assert process['all_processes_closed']and process['returncode']==0 and process['runtime_provenance']=='loaded_files_captured';assert permits_positive_audit(p/'process',process.get('operational_diagnostics'));actual={r['path']:r for r in json.loads((p/'process/loaded-files.json').read_bytes())};assert actual==prior
    analyses=[]
    for suffix,policy in [('reset','reset_per_trial'),('preserve','preserve_neuron_dynamics')]:
        result=analyze(restored/'baseline-long-reset-job.json',restored/('reference-'+suffix)/'output/native',restored/('t560-'+suffix)/'output/native',tick=560,reset_policy=policy);write(out/('analysis-t560-'+suffix+'.json'),result);objects['analysis-t560-'+suffix+'.json']=store(out/('analysis-t560-'+suffix+'.json'),nas);analyses.append(dict(policy=policy,counts=result['observed_counts'],reference_counts=result['reference_counts'],prefix_verified=result['prefix_comparability_verified'],prefix=result['probe_prefix']))
    write(out/'reader.json',dict(restoration=reader,full_native_runs_reaudited=4,analyses=analyses,all_actual_loaded_file_bytes_match_accepted_baseline=True,new_training=False,threshold_selected=False,scientific_verdict=None));objects['reader.json']=store(out/'reader.json',nas);objects['producer-result.json']=store(incoming/'producer-result.json',nas)
    catalog=nas/'experiments/2026-11-26/Branch-fourth-t560-pair-accepted-fq18.json';write(catalog,dict(kind='timelearner_fourth_history_complete_primary_and_prefix_catalog',schema_version=1,members=351,objects=objects,all351_primary_member_bytes_independently_verified=True,full_native_runs_reaudited=4,analyses=analyses,loaded_file_bytes_catalog='experiments/2026-11-26/Windows8-native-transfer-fn72.json',new_training=False,threshold_selected=False,independent_holdout=False,scientific_verdict=None));write(out/'terminal.json',dict(execution='completed',catalog=file_record(catalog),analyses=analyses));print(json.dumps(dict(catalog=file_record(catalog),analyses=analyses)))
    gate_catalog=nas/'experiments/2026-11-26/Branch-fourth-prefix-analysis6-fq9.json';gate=json.loads(gate_catalog.read_bytes());gate_out=out/'prefix-test-reader';gate_out.mkdir()
    for n,r in gate['objects'].items():materialize(r,gate_out/'package'/n,nas)
    gr=restore_native_bundle(gate_out/'package/bundle.json',gate_out/'restored');assert gr['archive_members_verified']==32;v=json.loads((gate_out/'restored/validation/result.json').read_bytes());assert v['assertion_status']=='passed'and v['executed_tests']==6 and not v['skipped'];assert inspect(Path('/media/user/Data/TimeLearnerRefactor/readbacks/fourth-prefix-analysis6-m40-fq9/process/contained'))['all_processes_closed']
    write(gate_out/'reader.json',dict(restoration=gr,validation=v,original_test_group_closed=True));record=dict(gate,all32_primary_member_bytes_independently_verified=True,independent_restoration_pending=False,independent_reader=store(gate_out/'reader.json',nas));accepted_catalog=nas/'experiments/2026-11-26/Branch-fourth-prefix-analysis6-accepted-fq18.json';write(accepted_catalog,record);print(json.dumps(dict(gate_catalog=file_record(accepted_catalog))))
except BaseException as e:
    write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
