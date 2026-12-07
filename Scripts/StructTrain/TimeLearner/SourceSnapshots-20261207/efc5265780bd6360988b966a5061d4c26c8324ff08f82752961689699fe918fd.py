from pathlib import Path
import json, os, sys, subprocess, hashlib, shutil, traceback, datetime
sys.dont_write_bytecode = True
c=Path(__file__).resolve().parent
q=json.loads((c/'request.json').read_bytes())
source=Path('/home/user/Nmsdk-operators/shared-sdk-recognition-fr555')
sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import file_record, loaded_process_files
from Scripts.StructTrain.TimeLearner.owned_python_job import _source_snapshot
from Scripts.StructTrain.TimeLearner.portable_primary import create_native_bundle
from Scripts.StructTrain.TimeLearner.external_archive import store
out=Path(q['output']);out.mkdir()
log=(out/'worker.log').open('x',buffering=1);sys.stdout=log;sys.stderr=log
def load(p):return json.loads(p.read_bytes())
def write(p,v):p.write_bytes((json.dumps(v,indent=2,allow_nan=False)+'\n').encode())
try:
    write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    before=_source_snapshot(source,'122b27b51655941d36198d78d5a7ff0aba80840e');write(out/'source-before.json',before)
    nas=Path('/mnt/disk4tb/Nmsdk-StructTrainExpArchive')
    assert load(nas/'archive.root.json')['authoritative_root']=='/media/user/Data/Nmsdk-StructTrainExpArchive'
    assert shutil.disk_usage(out).free>8*1024**3
    native=Path('/home/user/Nmsdk-experiments/Classic-cap24-1274-independent-fr685/restored/training/train/native')
    p=native/'train_stopped_summary.json';record=file_record(p)
    assert(record['size'],record['sha256'])==(56912465,'60444e46d1e15c8b952cd9941ffc2cc0a14e59320a8af4e2d2080d1c5024a505')
    s=load(p);h=s['historical_summary'];event=s['terminal_event'];cs=h['candidates']
    assert s['outcome']=='budget_exhausted' and s['certificate'] is None and len(cs)==23
    assert event['fresh_all_input_verification'] is False and event['status']=='restored'
    assert event['actual_model_revision']=='b1430c16b95da83567a01dcd314dbec36c92d2f6965308119ba66b0e14d0f2fc'
    rows=[];groups={}
    tol=h['tolerances'];write(out/'source-tolerances.json',tol)
    for a in cs:
        row={key:a[key] for key in ['input_index','trial_id','anchor_trial_id','measurement_group_id','model_epoch','model_revision','parameters','full_parameters','timing_low','timing_high','amplitude_residual','within_timing','within_amplitude','measurement_purpose','parameter_change_cost']}
        rows.append(row)
        geometry=json.loads(json.dumps(a['full_parameters']));geometry[a['input_index']]['synapses']=None
        key=json.dumps([a['input_index'],geometry],sort_keys=True,separators=(',',':'))
        groups.setdefault(key,dict(input_index=a['input_index'],geometry_except_owned_count=geometry,points=[]))['points'].append(row)
    grouped=[]
    for g in groups.values():
        points=sorted(g['points'],key=lambda a:a['parameters']['synapses'])
        brackets=[]
        for a,b in zip(points,points[1:]):
            if a['within_timing'] and b['within_timing'] and b['parameters']['synapses']-a['parameters']['synapses']==1 and (a['amplitude_residual']<0)!=(b['amplitude_residual']<0):
                brackets.append(dict(left_trial=a['trial_id'],right_trial=b['trial_id'],left_count=a['parameters']['synapses'],right_count=b['parameters']['synapses'],left_residual=a['amplitude_residual'],right_residual=b['amplitude_residual']))
        grouped.append(dict(**g,adjacent_measured_brackets=brackets))
    selected=event['selected'];matches=[a for a in cs if a['trial_id']==selected['trial_id']]
    assert len(matches)==1
    chosen=matches[0];assert chosen['full_parameters']==selected['parameters']==event['actual_parameters']
    assert chosen['model_epoch']==selected['model_epoch'] and chosen['input_index']==selected['input_index']
    input0=[a for a in cs if a['input_index']==0 and a['parameters']['length']==241 and a['parameters']['synapses'] in (12,13,14)]
    assert len(input0)==3
    terminal={k:v for k,v in event.items() if k not in ['selected','source_neuron_identity','source_dataset_identity','source_capacitance_state','selected_probe_packets']}
    terminal['selected']={k:v for k,v in selected.items() if k not in ['neuron_identity','dataset_identity','capacitance_state']}
    result=dict(kind='actual_Classic_cap24_audited_search_history_analysis',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_summary=record,
        source_catalog=q['source_catalog'],independent_full_primary_catalog=q['independent_catalog'],PulseLib_commit=q['PulseLib_commit'],source_code_records=q['source_code_records'],
        observed_candidates=len(cs),per_input_counts={str(i):sum(a['input_index']==i for a in cs) for i in range(4)},rows=rows,geometry_groups=grouped,terminal=terminal,selected_measurement=chosen,
        source_search_probes=h['search_probes'],source_applied_edits=h['applied_edits'],source_composite_counters=h['composite_counters'],final_group_ids=h['final_group_ids'],
        findings=dict(selected_boundary_is_one_measured_whole_graph=True,per_input_global_optimality_established=False,
            selected_input_index=chosen['input_index'],input0_final_count_in_selected_other_input_background=14,input0_previous_13_has_smaller_observed_absolute_residual=True,
            previous_13_full_graph_differs_from_selected=True,old_measurements_not_rebound_to_actual_epoch=True,
            stopping_reason='native_training_time_budget_exhausted',candidate_limit_reached=False,
            no_candidate_has_both_original_tolerances=not any(a['within_timing'] and a['within_amplitude'] for a in cs),
            ns14_vs_ns13_not_a_proven_ranking_bug=True,restoring_a_mixed_per_input_vector_would_require_new_measurement=True),
        numerical_analysis_is_descriptive=True,algorithm_changed=False,new_Train=False,new_native_calculation=False,certificate_inferred=False,scientific_verdict=None)
    assert result['findings']['no_candidate_has_both_original_tolerances']
    write(out/'analysis.json',result)
    assert file_record(p)==record and _source_snapshot(source,'122b27b51655941d36198d78d5a7ff0aba80840e')==before
    write(out/'source-after.json',before)
    dll=loaded_process_files(os.getpid(),Path(sys.executable));write(out/'reader-loaded-files.json',dll)
    for a in dll:
        assert file_record(Path(a['path']))==a
        folder=out/'reader-loaded-bytes';folder.mkdir(exist_ok=True);dest=folder/a['sha256']
        if not dest.exists():shutil.copyfile(a['path'],dest)
        assert(dest.stat().st_size,hashlib.sha256(dest.read_bytes()).hexdigest())==(a['size'],a['sha256'])
    files={p.relative_to(out).as_posix():p for p in out.rglob('*') if p.is_file() and p.name!='worker.log'}
    for p in c.rglob('*'):
        if p.is_file() and '.git' not in p.relative_to(c).parts:files['controls/'+p.relative_to(c).as_posix()]=p
    bundle=out/'controls.bundle';subprocess.run(['git','-C',str(c),'bundle','create',str(bundle),'HEAD'],check=True,capture_output=True);files['controls.bundle']=bundle
    packed=create_native_bundle(files,out/'evidence',dictionary_bytes=8*1024**2,deduplicate_content=True)
    catalog=dict(kind='Classic_cap24_search_history_analysis_evidence',schema_version=1,members=len(packed['members']),objects={n:store(out/'evidence'/n,nas)for n in ['bundle.json','primary.tar.xz']},
        source_catalog=q['source_catalog'],independent_catalog=q['independent_catalog'],analysis=file_record(out/'analysis.json'),controls_commit=subprocess.check_output(['git','-C',str(c),'rev-parse','HEAD']).decode().strip(),source_summary_sha256=record['sha256'],new_Train=False,new_native_calculation=False,scientific_verdict=None)
    target=nas/'experiments/2026-11-28/Classic-cap24-search-history-analysis-fr703.json';assert not target.exists();write(target,catalog)
    write(out/'terminal.json',dict(execution='completed',validity='valid',catalog=file_record(target),analysis=file_record(out/'analysis.json'),selected_input_index=chosen['input_index'],selected_epoch=chosen['model_epoch'],per_input_counts=result['per_input_counts'],new_Train=False))
except BaseException as e:
    write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
