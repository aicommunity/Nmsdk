from pathlib import Path
import sys,os,json,subprocess,traceback
sys.dont_write_bytecode=True
out=Path('/home/user/Nmsdk-experiments/jump12-fourth-independent-worker4-fq38');log=(out/'worker.log').open('x',encoding='utf-8',buffering=1);sys.stdout=log;sys.stderr=log
def write(p,v):
    with p.open('x',encoding='utf-8')as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n')
try:
    write(out/'owner.json',dict(pid=os.getpid(),start_ticks=Path('/proc/self/stat').read_text().rsplit(')',1)[1].split()[19],boot_id=Path('/proc/sys/kernel/random/boot_id').read_text().strip()))
    old=Path('/home/user/Nmsdk-operators/fourth-history-fp41');actor=Path('/home/user/Nmsdk-operators/jump12-fourth-reader-fq38');commit='720c02095beae4152fe41550022a3488f8760815';commands=[]
    def git(root,*args):
        r=subprocess.run(['git','-c','gc.auto=0','-c','maintenance.auto=false','-C',str(root),*args],capture_output=True,text=True,timeout=300);commands.append(dict(arguments=list(args),returncode=r.returncode,stdout=r.stdout[-2000:],stderr=r.stderr[-2000:]));assert r.returncode==0,commands[-1];return r.stdout.strip()
    assert not actor.exists()and not git(old,'status','--porcelain','--untracked-files=all','--ignore-submodules=all');assert Path('/home/user/Nmsdk-experiments/branch-complete-primary-worker4-fq32/terminal.json').is_file();git(old,'fetch','origin','codex/timelearner-parameterized-native-gates-20261126');git(old,'worktree','add','--detach',str(actor),commit);assert git(actor,'rev-parse','HEAD')==commit and not git(actor,'status','--porcelain','--untracked-files=all','--ignore-submodules=all');write(out/'source-preparation.json',dict(actor=str(actor),commit=commit,commands=commands,existing_Nmsdk_source_unchanged=True,new_full_clone=False));sys.path.insert(0,str(actor))
    from Scripts.StructTrain.TimeLearner.portable_primary import restore_native_bundle,RETAIN_ALIASES
    from Scripts.StructTrain.TimeLearner.frozen_fourth_pulse_analysis import analyze
    from Scripts.StructTrain.TimeLearner.native_evidence import load
    restorations={}
    for name,count in [('reference',351),('jump12',251)]:
        restorations[name]=restore_native_bundle(out/'packages'/name/'bundle.json',out/'restored'/name,compatibility=RETAIN_ALIASES);assert restorations[name]['archive_members_verified']==count
    write(out/'restoration.json',restorations);analyses=[]
    for tick in [800,880]:
        for suffix,policy in [('reset','reset_per_trial'),('preserve','preserve_neuron_dynamics')]:
            baseline=out/'restored/jump12/source-long-reset-job.json';reference=out/'restored/reference'/('reference-'+suffix)/'output/native';actual=out/'restored/jump12/fourth-history'/('t'+str(tick)+'-'+suffix)/'run/native';result=analyze(baseline,reference,actual,tick=tick,reset_policy=policy);write(out/('analysis-t'+str(tick)+'-'+suffix+'.json'),result);assert result['prefix_comparability_verified'];analyses.append(dict(tick=tick,policy=policy,counts=result['observed_counts'],prefix=result['probe_prefix'],common_five_complete_responses_preserved=True))
    assert not git(actor,'status','--porcelain','--untracked-files=all','--ignore-submodules=all');write(out/'terminal.json',dict(execution='completed',native_experiment_restarted=False,all602_member_bytes_independently_restored=True,four_changed_native_runs_reaudited=True,analyses=analyses,publication_pending=True,source_root_commit=commit,scientific_verdict=None))
except BaseException as e:
    write(out/'failure.json',dict(error=str(e),traceback=traceback.format_exc()));raise
