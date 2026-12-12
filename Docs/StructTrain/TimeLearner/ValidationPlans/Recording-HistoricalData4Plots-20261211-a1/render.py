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
from Scripts.StructTrain.TimeLearner.probe_reports import render_probe
restored=out/'restored';tree_primary_bundle.restore(cache/'result.json',restored)
manifest=load(Path(q['corpus'])/'manifest.json');captured=load(cache/'validation.json');assert captured['conversions']==600 and captured['samples']==2160600
for n,r in manifest['members'].items():assert (restored/'original'/n).stat().st_size==r['bytes'] and sha(restored/'original'/n)==r['sha256']
lookup={r['source']:r for r in captured['conversions_detail']};reports=[];images=[]
for name in ('Classic-threshold-low','Classic-threshold-training100','Branch-threshold-low','Branch-threshold-training100'):
 native=restored/'original/study/runs'/name/'native';selection=select_failure_boundary(native);selected=selection['probes'][-1];relative='study/runs/'+name+'/native/'+str(Path(selected['packet']).with_suffix('.csv'))
 row=lookup[relative];packet_path=native/selected['packet'];packet=load(packet_path);container=restored/'converted'/row['container'];assert sha(container)==row['container_sha256']
 audit=audit_probe(packet,container);assert dict(result=audit)==row['audit'] and not audit['valid_observation']
 folder=out/'plots'/name;folder.parent.mkdir(exist_ok=True);render_probe(packet_path,container,folder,allow_incomplete=True)
 plotted=load(folder/'manifest.json');assert plotted['source_trace_sha256']==row['container_sha256'] and plotted['primary_audit']==audit and plotted['scientific_verdict'] is None
 channel=selection['input_index'] if name.startswith('Classic') else 0;views=plotted['figures'][channel]['views'];assert views
 images.append(str((folder/next(f for f in views[0]['files'] if f.endswith('.png'))).relative_to(out)))
 if name.endswith('training100'):images.append(str((folder/next(f for f in views[-1]['files'] if f.endswith('.png'))).relative_to(out)))
 reports.append(dict(condition=name,trial_id=selected['trial_id'],input_id=selection['input_id'],observed_soma_channel=channel,source_container_sha256=row['container_sha256'],report_manifest_sha256=sha(folder/'manifest.json'),valid_observation=False))
assert len(images)==len(set(images))==6
for n,r in q['cache_records'].items():assert sha(cache/n)==r['sha256']
result=dict(kind='published_historical_probe_plots',schema_version=1,execution='completed',restored_original_members=len(manifest['members']),published_conversions=600,published_samples=2160600,plotted_terminal_probes=4,representative_images=images,reports=reports,read_from_verified_Data4_objects=True,plots_use_converted_nmrec_only=True,visual_acceptance_complete=False,full_R1_R4_acceptance=False,scientific_verdict=None)
(out/'validation.json').write_text(json.dumps(result,indent=2)+chr(10),encoding='utf-8')
