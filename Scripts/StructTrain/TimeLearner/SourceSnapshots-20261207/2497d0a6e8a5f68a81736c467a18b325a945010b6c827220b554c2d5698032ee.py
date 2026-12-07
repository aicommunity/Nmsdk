import json,os,ast,hashlib
base='/media/user/Data/NmsdkRuntime/TimeLearnerAudit-20261014/worktree-f3296ff/Bin/Configs/SpikeSamples/StructTrain/_repro/TimeLearnerMatrixRuns/a48e2bd-br480-rmin10-sharedfixed005-20261014'
def load(p): return json.load(open(os.path.join(base,p),encoding='utf8'))
q=load('queue_status.json'); w=load('W04/wave_status.json')
res=load('W04/W04_BR480_N1_PSIoff/attempt-0001/matrix_result.json')
prov=load('W04/W04_BR480_N1_PSIoff/attempt-0001/provenance.json')
print('queue',json.dumps({k:q.get(k) for k in ('run_id','run_fingerprint','status','started_utc','finished_utc')},separators=(',',':')))
print('wave',json.dumps({k:w.get(k) for k in ('branch_gamma_mode','branch_rs_rm_limit','run_complete','training_stop_cases','evaluation_error_cases','quality_failure_cases')},separators=(',',':')))
print('result',json.dumps({k:res.get(k) for k in ('train_status','training_convergence','training_failure_phase','training_failure_reason','posttune_quality','separation_quality','detection_quality','after','child_rc','failure_class','fail_notes','case_fingerprint','matrix_run_fingerprint')},ensure_ascii=False,separators=(',',':')))
print('provenance',json.dumps({k:prov.get(k) for k in ('root_git','gitlinks','binary_sha256','source_changed_during_run','binary_changed_during_run','training_config_changed_during_run','inputs_mutated_during_run','training_audit','run_id')},ensure_ascii=False,separators=(',',':')))
p=os.path.join(base,'W04/W04_BR480_N1_PSIoff/attempt-0001/Train/TimeLearnerTrainingAudit.log')
data=open(p,'rb').read(); print('audit_sha256',hashlib.sha256(data).hexdigest(),'audit_bytes',len(data))
for line in data.decode('utf8','replace').splitlines():
    row={}
    for item in line.split(';'):
        if '=' in item:
            k,v=item.split('=',1); row[k]=v
    if row.get('kind') not in ('reset','iteration'): continue
    def arr(name): return ast.literal_eval(row.get(name,'[]'))
    lb=arr('length_before'); la=arr('length_after'); rs=arr('tip_r'); pa=arr('peak_amp'); pv=arr('peak_valid'); gb=arr('attenuation_gamma_by_input')
    print('audit',row.get('kind'),row.get('iter'),'active',row.get('active_dendrite'),'phase',row.get('phase'),'fail',row.get('failure_reason'),'eol',row.get('eol_sync'),row.get('eol_amp'),'gamma',row.get('attenuation_gamma'),'per_input',row.get('per_input_attenuation_gamma'),'g1',gb[1] if len(gb)>1 else None,'g2',gb[2] if len(gb)>2 else None,'L1',lb[1] if len(lb)>1 else None,'->',la[1] if len(la)>1 else None,'Rs1',rs[1] if len(rs)>1 else None,'peak1',pa[1] if len(pa)>1 else None,'valid1',pv[1] if len(pv)>1 else None,'L2',la[2] if len(la)>2 else None,'Rs2',rs[2] if len(rs)>2 else None)
