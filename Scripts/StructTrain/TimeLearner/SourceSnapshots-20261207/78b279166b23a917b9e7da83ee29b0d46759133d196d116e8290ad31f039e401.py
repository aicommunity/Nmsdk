import hashlib
p='/media/user/Data/NmsdkStructTrainArchive/TimeLearnerAudit-20261014-rsfloor/runs/a48e2bd-br480-rmin10-20261014/W04/W04_BR480_N1_PSIoff/attempt-0001/Train/TimeLearnerTrainingAudit.log'
rows=[]
for line in open(p,encoding='utf8'):
    row={}
    for item in line.rstrip().split(';'):
        if '=' in item:
            k,v=item.split('=',1); row[k]=v
    rows.append(row)
for row in rows[-4:]:
    fields=('kind','iter','phase','need','active_dendrite','active_pulse','pulse_index','eol_sync','eol_amp','failure_reason','last_length_delta','last_length_dendrite','length_before','length_after','length_status','tip_r','res_status','synapse_status','peak_amp','peak_valid','peak_seen','peak_locked','last_abs_dt','amp_dt','amp_dt_skip_count')
    print(' '.join(f'{k}={row[k]}' for k in fields if k in row))
