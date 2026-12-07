from pathlib import Path
import hashlib,json,sys,os
sys.dont_write_bytecode=True
out=Path('E:/Science-Repo/TimeLearner-Documents/2026-11-26-Branch32-scientific-fj10');assert hashlib.sha256((out/'recorded-target-extrema-fj13.json').read_bytes()).hexdigest()==hashlib.sha256((out/'recorded-target-extrema-fj14.json').read_bytes()).hexdigest();g=out/'pairs/r3-short-fj12';rows={role:json.loads((g/'observations'/('r3-short-'+role)/'trial-5.json').read_bytes())for role in ['reset','preserve']};r=json.loads((out/'recorded-target-extrema-fj14.json').read_bytes());assert r['maximum_soma_LT_recording_difference']==0
for o in rows.values():assert o['complete']and o['valid']and not o['censored']and o['frequency_hz']==2000 and all(s['lt_potential']==s['soma'][0]for s in o['samples'])
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':11,'svg.fonttype':'none'})
fig=plt.figure(figsize=(12,10.2),layout='constrained');grid=fig.add_gridspec(3,2,height_ratios=[1.35,1,.42]);whole=fig.add_subplot(grid[0,:]);zooms=[fig.add_subplot(grid[1,k])for k in range(2)];rasters=[fig.add_subplot(grid[2,k],sharex=zooms[k])for k in range(2)];colors={'reset':'#1460aa','preserve':'#9b258a'};labels={'reset':'Сброс перед пробой','preserve':'Сохранение динамики'};threshold=.09864679711103091;windows=[(230,255),(470,495)]
for role,o in rows.items():
 onset=o['stimulus_onset'];times=[(s['time']-onset)*1000 for s in o['samples']];values=[s['soma'][0]for s in o['samples']];whole.plot(times,values,color=colors[role],lw=1.8,label=labels[role]);whole.vlines([(t-onset)*1000 for t in o['spike_times']],0,.113,color=colors[role],linestyles='--',lw=1.2)
 for ax,raster,window in zip(zooms,rasters,windows):
  pairs=[(t,v)for t,v in zip(times,values)if window[0]<=t<=window[1]];ax.plot([t for t,v in pairs],[v for t,v in pairs],color=colors[role],lw=1.6,marker='.',ms=3)
  eventtimes=[(t-onset)*1000 for t in o['spike_times']if window[0]<=(t-onset)*1000<=window[1]];lane=0 if role=='reset' else 1;raster.vlines(eventtimes,lane-.23,lane+.23,color=colors[role],lw=2.5)
for ax in [whole,*zooms]:
 ax.set_ylim(-.003,.114);ax.axhline(threshold,color='#3a8a42',ls=':',lw=1.4,label='Порог низкопороговой зоны'if ax is whole else None);ax.grid(alpha=.23);ax.set_ylabel('Потенциал сомы, усл. ед.')
 for t in [0,80,240,480]:ax.axvline(t,color='#ee873b',lw=1.2,label='Входной импульс'if t==0 and ax is whole else None)
whole.set_xlim(-10,680);whole.set_title('Положительная часть полного записанного окна');whole.set_xlabel('Время от первого входного импульса, мс');fig.legend(*whole.get_legend_handles_labels(),loc='lower center',bbox_to_anchor=(.5,-.09),ncol=2,fontsize=11)
for ax,window,title in zip(zooms,windows,['После третьего импульса','После четвёртого импульса']):ax.set_xlim(*window);ax.set_title(title);ax.set_xlabel('Время, мс')
for raster,window in zip(rasters,windows):
 raster.set_xlim(*window);raster.set_ylim(-.5,1.5);raster.set_yticks([0,1],['Сброс','Сохранение']);raster.set_xlabel('Время, мс');raster.grid(axis='x',alpha=.23)
 for t in [240,480]:raster.axvline(t,color='#ee873b',lw=1.2)
zooms[0].annotate('',xy=(242,.105),xytext=(240,.105),arrowprops={'arrowstyle':'<->','color':'#5a3367'});zooms[0].text(241,.108,'2,0 мс',ha='center',va='bottom',fontsize=10);zooms[1].annotate('',xy=(483.5,.105),xytext=(480,.105),arrowprops={'arrowstyle':'<->','color':'#5a3367'});zooms[1].text(481.75,.108,'3,5 мс',ha='center',va='bottom',fontsize=10)
fig.suptitle('Общая ветвь при коротком периоде предъявления\nЦель на шестой позиции; зарегистрированные выходы показаны штрихами',fontsize=15)
folder=g/'timing-detail-v2';assert not folder.exists();folder.mkdir();files=[]
for suffix in ['png','svg']:
 path=folder/('target-third-and-fourth-impulses.'+suffix);fig.savefig(path,dpi=180,bbox_inches='tight');raw=path.read_bytes();files.append(dict(name=path.name,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
plt.close(fig);metadata=dict(kind='timelearner_Branch32_r3_short_recorded_timing_detail',schema_version=1,source_observations={role:dict(path='observations/r3-short-'+role+'/trial-5.json',bytes=len((g/'observations'/('r3-short-'+role)/'trial-5.json').read_bytes()),sha256=hashlib.sha256((g/'observations'/('r3-short-'+role)/'trial-5.json').read_bytes()).hexdigest())for role in rows},actual_target_spikes_from_first_ms={role:[(t-o['stimulus_onset'])*1000 for t in o['spike_times']]for role,o in rows.items()},recorded_soma_equals_recorded_LT_potential=True,threshold=threshold,threshold_source=rows['reset']['threshold_potential_source'],positive_plot_limits=[-.003,.114],full_signed_recorded_windows_available_in_companion_gallery=True,zoom_windows_ms=windows,event_times_from_native_history=True,sample_step_ms=.5,files=files,new_classification_rule=False,new_simulation_performed=False,visually_reviewed=False);(folder/'manifest.json').write_text(json.dumps(metadata,indent=2)+'\n');print(json.dumps(dict(detail_figures=files,actual_target_spikes_from_first_ms=metadata['actual_target_spikes_from_first_ms'])))
