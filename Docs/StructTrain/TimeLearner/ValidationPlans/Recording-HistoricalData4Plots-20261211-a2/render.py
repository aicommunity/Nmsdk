import sys,os,json,hashlib,ctypes,shutil
from pathlib import Path
c=Path(__file__).parent;q=json.loads((c/'request.json').read_bytes());out=Path(q['output']);source=Path(q['source']);cache=Path(q['cache']);sys.path.insert(0,str(source))
ctypes.windll.kernel32.GetCurrentProcess.restype=ctypes.c_void_p
ctypes.windll.kernel32.SetPriorityClass.argtypes=[ctypes.c_void_p,ctypes.c_ulong]
assert ctypes.windll.kernel32.SetPriorityClass(ctypes.windll.kernel32.GetCurrentProcess(),0x4000)
(out/'tmp').mkdir();(out/'mplconfig').mkdir();os.environ.update(TEMP=str(out/'tmp'),TMP=str(out/'tmp'),MPLCONFIGDIR=str(out/'mplconfig'),MPLBACKEND='Agg',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
font=q['font_cache'];assert sha(Path(font['path']))==font['sha256'];shutil.copyfile(font['path'],out/'mplconfig/fontlist-v390.json')
for n,r in q['cache_records'].items():assert (cache/n).stat().st_size==r['bytes'] and sha(cache/n)==r['sha256']
from Scripts.StructTrain.TimeLearner import tree_primary_bundle
from Scripts.StructTrain.TimeLearner.native_evidence import load,audit_probe
from Scripts.StructTrain.TimeLearner.stock_failure_reports import select_failure_boundary
from Scripts.StructTrain.TimeLearner.trace_io import probe_rows
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
restored=out/'restored';tree_primary_bundle.restore(cache/'result.json',restored)
manifest_path=Path(q['corpus'])/'manifest.json';manifest_sha=sha(manifest_path);manifest=load(manifest_path);captured=load(cache/'validation.json')
assert len(manifest['members'])==1370 and captured['conversions']==600 and captured['samples']==2160600
for n,r in manifest['members'].items():assert (restored/'original'/n).stat().st_size==r['bytes'] and sha(restored/'original'/n)==r['sha256']
lookup={r['source']:r for r in captured['conversions_detail']};reports=[];images=[];plots=out/'plots';plots.mkdir()
for name in ('Classic-threshold-low','Classic-threshold-training100','Branch-threshold-low','Branch-threshold-training100'):
 native=restored/'original/study/runs'/name/'native';selection=select_failure_boundary(native);selected=selection['probes'][-1];relative='study/runs/'+name+'/native/'+str(Path(selected['packet']).with_suffix('.csv'))
 row=lookup[relative];packet=load(native/selected['packet']);container=restored/'converted'/row['container'];assert sha(container)==row['container_sha256']
 audit=audit_probe(packet,container);assert dict(result=audit)==row['audit'] and not audit['valid_observation']
 data=iter(probe_rows(container,packet));columns=next(data);samples=[[float(v) for v in sample] for sample in data];assert len(samples)==row['samples']
 width=len(columns)-2;active=selection['input_index'] if name.startswith('Classic') else 0;assert 0<=active<width
 windows=[('overview',0,len(samples))]
 if name.endswith('training100'):
  peak=max(range(len(samples)),key=lambda i:samples[i][2+active]);first=max(0,min(peak-50,len(samples)-100));windows.append(('actual-100-samples',first,min(first+100,len(samples))))
 for view,first,last in windows:
  chosen=samples[first:last];times=[r[0] for r in chosen];fig,(ax,stim)=plt.subplots(2,1,figsize=(14,7),sharex=True,gridspec_kw={'height_ratios':[3,1]},constrained_layout=True)
  for channel in range(width):ax.plot(times,[r[2+channel] for r in chosen],linewidth=1.0,label='Soma'+str(channel+1)+(' (active input)' if channel==active else ''))
  stim.step(times,[r[1] for r in chosen],where='post',color='#ce6b14',linewidth=1,label='Actual shared input samples')
  ax.set_ylabel('Raw SumPotential (model units; SI unverified)');stim.set_ylabel('Input');stim.set_xlabel('Actual recorded model time (s)')
  ax.grid(alpha=.25);stim.grid(alpha=.25);ax.legend(loc='upper right');stim.legend(loc='upper right')
  ax.set_title(name+' | '+selected['trial_id'].split('/')[-1]+' | '+view+' | complete='+str(selected['complete'])+', valid=False')
  fig.suptitle('Training probe diagnostic. LT / threshold / spikes are unavailable in this legacy probe schema.',fontsize=10)
  stem=plots/(name+'-'+view)
  for suffix in ('.png','.svg','.pdf'):fig.savefig(stem.with_suffix(suffix),dpi=160)
  plt.close(fig);images.append(str(stem.with_suffix('.png').relative_to(out)))
 reports.append(dict(condition=name,trial_id=selected['trial_id'],input_id=selection['input_id'],observed_soma_channels=width,active_soma_channel=active,source_container_sha256=row['container_sha256'],valid_observation=False))
assert len(images)==len(set(images))==6 and sha(manifest_path)==manifest_sha
for n,r in q['cache_records'].items():assert sha(cache/n)==r['sha256']
result=dict(kind='published_historical_probe_plots',schema_version=1,execution='completed',restored_original_members=1370,published_conversions=600,published_samples=2160600,plotted_terminal_probes=4,representative_images=images,reports=reports,read_from_verified_Data4_objects=True,plots_use_converted_nmrec_only=True,overview_includes_every_recorded_soma=True,no_decimation_or_averaging=True,detail_uses_actual100timestamps=True,visual_acceptance_complete=False,full_R1_R4_acceptance=False,scientific_verdict=None)
(out/'validation.json').write_text(json.dumps(result,indent=2)+chr(10),encoding='utf-8')
