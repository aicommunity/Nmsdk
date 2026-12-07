from pathlib import Path
import sys,json,csv,math,hashlib
sys.dont_write_bytecode=True
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
source=Path('/home/user/timelearner-refactor/source-traversal-native-sdk-elder-dv7');sys.path.insert(0,str(source))
from Scripts.StructTrain.TimeLearner.runtime import file_record
out=Path('/home/user/timelearner-refactor/readbacks/branch-count24-ambiguous-figure-fr438');out.mkdir()
native=Path('/home/user/timelearner-refactor/readbacks/branch-current-count24-elder-fr372/train/native')
rows=[];records={}
for index in range(379,385):
 stem='train_stopped_trial_'+str(index);meta=native/(stem+'.json');trace=native/(stem+'.csv');records[meta.name]=file_record(meta);records[trace.name]=file_record(trace);z=json.loads(meta.read_bytes());obs=z['observation'];spec=obs['specification'];assert obs['complete']and obs['valid']and obs['sample_count']==3601
 assert z['prepared']['selected_input_index']==1
 with trace.open(newline='')as f:
  reader=csv.DictReader(f);assert reader.fieldnames==['time','stimulus','soma0'];data=[tuple(float(r[k])for k in reader.fieldnames)for r in reader]
 assert len(data)==3601 and all(all(math.isfinite(v)for v in r)for r in data)
 assert all(data[i+1][0]>data[i][0]for i in range(len(data)-1))
 rows.append(dict(index=index,meta=z,time=[r[0]-spec['begin']for r in data],signal=[r[2]for r in data],stimulus=[r[1]for r in data],ordinals=spec['stimulus_subset']['source_ordinals']))
full=[r for r in rows if r['ordinals']==[0,1,2,3]];omission=[r for r in rows if r['ordinals']==[0,2,3]];assert len(full)==2 and len(omission)==1
a,b=full;o=omission[0];assert max(abs(x-y)for x,y in zip(a['time'],o['time']))<1e-9
assert a['signal']==b['signal'];x=[1000*(t-.01)for t in a['time']];delta=[f-m for f,m in zip(a['signal'],o['signal'])]
plt.rcParams.update({'font.size':12,'axes.titlesize':13,'legend.fontsize':11})
fig,axes=plt.subplots(3,1,figsize=(14,11),sharex=True,layout='constrained')
fig.suptitle('Branch Count24: final rejected measurement group64\nAssigned pulse1 (80ms); ambiguity is the recorded training outcome',fontsize=16)
axes[0].plot(x,a['signal'],label='Full burst, first recording',color='#1554aa',linewidth=2)
axes[0].plot(x,b['signal'],label='Full burst, repeated recording (identical)',color='#7633a8',linewidth=1,linestyle='--')
ax=axes[0].twinx();ax.plot(x,a['stimulus'],color='#e67e22',linewidth=.8,alpha=.8,label='Recorded generator output');ax.set_ylabel('Actual input');ax.set_ylim(-.04,1.25)
axes[0].set_title('Two actual full-burst recordings; input pulses are overlaid');axes[0].legend(loc='upper left');ax.legend(loc='upper right')
axes[1].plot(x,a['signal'],label='Full burst: 0,80,240,480ms',color='#1554aa',linewidth=2)
axes[1].plot(x,o['signal'],label='Assigned pulse1 omitted: 0,240,480ms',color='#b54538',linewidth=1.7)
axes[1].set_title('Recorded full burst and matched omission of the assigned pulse');axes[1].legend()
axes[2].plot(x,delta,color='#14845a',linewidth=2,label='Full recording minus omission recording')
axes[2].axhline(0,color='#777777',linewidth=.7);axes[2].set_title('Difference of recorded reactions; no isolated-pulse response is inferred');axes[2].legend()
for axis in axes:
 axis.set_ylabel('SumPotential [native units]');axis.grid(alpha=.25)
 for t in [0,80,240,480]:axis.axvline(t,color='#e67e22',alpha=.35,linewidth=.8)
 axis.axvline(80,color='#b54538',alpha=.8,linewidth=1,linestyle=':')
axes[-1].set_xlabel('Time from first input pulse [ms]');axes[-1].set_xlim(x[0],x[-1])
for suffix in ['png','svg']:fig.savefig(out/('rejected-group64.'+suffix),dpi=180)
plt.close(fig)
for name,r in records.items():assert file_record(native/name)==r
record=dict(kind='timelearner_actual_Branch_ambiguous_group_waveform_diagnostic',schema_version=1,source_records=records,source_group=64,selected_input_index=1,source_raw_trials=[r['index']for r in rows],full_trials=[r['index']for r in full],omission_trial=o['index'],full_repeat_signals_identical=True,all_recorded_windows_complete=True,source_training_outcome='invalid_observation',source_training_reason='rejected_candidate_window:ambiguous',assignment_validity_not_overridden=True,peak_assignment_not_recomputed=True,classification_performed=False,matplotlib_version=matplotlib.__version__,plotting_process_native_mapping_not_captured=True,figures={n:file_record(out/n)for n in ['rejected-group64.png','rejected-group64.svg']},scientific_verdict=None)
(out/'analysis.json').write_bytes((json.dumps(record,indent=2)+'\n').encode());print(json.dumps(dict(completed=True,figures=record['figures'],full_trials=record['full_trials'],omission_trial=record['omission_trial'])))
