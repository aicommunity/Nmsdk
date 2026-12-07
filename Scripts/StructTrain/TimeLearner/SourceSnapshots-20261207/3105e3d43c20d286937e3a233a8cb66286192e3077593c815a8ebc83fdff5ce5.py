from pathlib import Path
import sys,os,json,subprocess,traceback
sys.dont_write_bytecode=True
out=Path('/home/user/Nmsdk-experiments/own-fourth-independent-worker4-fq51');out.mkdir();log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
def write(p,v):
    with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
    write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    actor=Path('/home/user/Nmsdk-operators/jump12-fourth-reader-fq38');commit='720c02095beae4152fe41550022a3488f8760815';r=subprocess.run(['git','-C',str(actor),'rev-parse','HEAD'],capture_output=True,text=True);assert r.returncode==0 and r.stdout.strip()==commit;sys.path.insert(0,str(actor));(out/'restored').mkdir();write(out/'source-preparation.json',dict(actor=str(actor),commit=commit,source_preparation_retained='/home/user/Nmsdk-experiments/jump12-fourth-independent-worker4-fq38/source-preparation.json',previous_failure_retained=True,no_native_experiment_restarted=True))
    from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
    from Scripts.StructTrain.TimeLearner.frozen_fourth_pulse_analysis import analyze
    from Scripts.StructTrain.TimeLearner.native_evidence import load
    restorations={}
    for name,count in [('reference',351),('worker4',320)]:
        restorations[name]=restore_native_bundle((Path('/home/user/Nmsdk-experiments/branch-complete-primary-worker4-fq32/packed/bundle.json') if name=='worker4' else Path('/home/user/Nmsdk-experiments/jump12-fourth-independent-worker4-fq38/packages/reference/bundle.json')),out/'restored'/name,compatibility=RETAIN_ALIASES);assert restorations[name]['archive_members_verified']==count
    write(out/'restoration.json',restorations);analyses=[]
    from Scripts.StructTrain.TimeLearner.native_pipeline_worker import audit_execution
    native=out/'restored/worker4/baseline/run/native';job=load(native/'job.json');baseline_audit=audit_execution('physical-model-evaluate',native,job,(job['source_model_data'],));assert baseline_audit['frozen_model_verified']and baseline_audit['metrics']['validity']=='valid'and len(baseline_audit['metrics']['trials'])==8;write(out/'baseline-native-audit.json',baseline_audit)
    for tick in [1040,1120]:
        for suffix,policy in [('reset','reset_per_trial'),('preserve','preserve_neuron_dynamics')]:
            baseline=out/'restored/worker4/baseline/run/native/job.json';reference=out/'restored/reference'/('reference-'+suffix)/'output/native';actual=out/'restored/worker4/fourth-history'/('t'+str(tick)+'-'+suffix)/'run/native';result=analyze(baseline,reference,actual,tick=tick,reset_policy=policy);write(out/('analysis-t'+str(tick)+'-'+suffix+'.json'),result);assert result['prefix_comparability_verified'];analyses.append(dict(tick=tick,policy=policy,counts=result['observed_counts'],prefix=result['probe_prefix'],common_five_complete_responses_preserved=True))
    assert not subprocess.check_output(['git','-C',str(actor),'status','--porcelain','--untracked-files=all','--ignore-submodules=all']).strip();write(out/'terminal.json',dict(execution='completed',native_experiment_restarted=False,all671_member_bytes_independently_restored=True,four_changed_native_runs_reaudited=True,analyses=analyses,publication_pending=True,source_root_commit=commit,scientific_verdict=None))
except BaseException as e:
    write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
