from pathlib import Path
from html.parser import HTMLParser
import datetime,hashlib,json,sys
sys.dont_write_bytecode=True
out=Path('E:/Science-Repo/TimeLearner-Documents/2026-11-26-q3-rotation4-preserve-fi5');fig=out/'scientific-figures';m=json.loads((fig/'manifest.json').read_bytes());records={p['name']:p for row in m['figures']for p in row['files']+row['positive_full_view']['files']};reviewed=[]
for i in range(8):
 for suffix in ['-positive-full.png','.png']:
  name='q3-rotation4-preserve-'+str(i)+suffix;p=fig/name;r=records[name];raw=p.read_bytes();assert len(raw)==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256'];reviewed.append(dict(path=str(p),size=len(raw),sha256=r['sha256']))
class Index(HTMLParser):
 def __init__(self):super().__init__();self.count={};self.links=[];self.ids=[]
 def handle_starttag(self,tag,attrs):
  self.count[tag]=self.count.get(tag,0)+1;a=dict(attrs)
  if 'id'in a:self.ids.append(a['id'])
  if 'href'in a:self.links.append(a['href'])
parser=Index();text=(fig/'index.html').read_text(encoding='utf-8');parser.feed(text);assert parser.count['section']==parser.count['figure']==parser.count['figcaption']==8 and len(parser.ids)==len(set(parser.ids))==8
for link in parser.links:
 if link.startswith('#'):assert link[1:]in parser.ids
 else:assert (fig/link).resolve().is_relative_to(out.resolve())and(fig/link).is_file(),link
for row in m['figures']:
 obs=json.loads((out/row['source_observation']['path']).read_bytes());onset=obs['stimulus_onset'];assert row['frequency_hz']==obs['frequency_hz']==2000 and row['relative_begin']==obs['begin']-onset and row['relative_end']==obs['end']-onset;expected=[]
 for n in range(len(obs['samples'][0]['soma'])):
  values=[s['soma'][n]for s in obs['samples']];value=max(values);expected.append(obs['samples'][values.index(value)]['time']-onset)
 assert expected==row['recorded_soma_maximum_times']
 assert row['relative_spike_times']==[t-onset for t in obs['spike_times']]
 assert row['relative_stimulus_times']==[t-onset for t in obs['stimulus_times']]
 for artifact in row['files']+row['positive_full_view']['files']:
  raw=(fig/artifact['name']).read_bytes();assert hashlib.sha256(raw).hexdigest()==artifact['sha256']and len(raw)==artifact['bytes']
assert text.count('Источник измерений')==8 and text.count('Впервые наибольшие записанные потенциалы')==8
assert hashlib.sha256((out/'plot_algorithm_trials.py').read_bytes()).hexdigest()==hashlib.sha256(Path('E:/Science-Repo/nmsdk-probe-budget-boundary/Scripts/StructTrain/TimeLearner/publications/plot_algorithm_trials.py').read_bytes()).hexdigest()
qa=dict(kind='timelearner_q3_rotation4_preserve_visual_review',schema_version=1,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),all_PNG_reviewed=True,reviewed_PNG=16,reviewed=reviewed,observations=8,actual_inputs_soma_curves_and_output_events_readable=True,complete_time_and_negative_recharge_retained=True,positive_full_time_and_zoom_views_reviewed=True,HTML_links_and_eight_source_references_checked=True,full_matrix_complete=False,new_native_calculation=False,scientific_verdict=None);p=out/'visual-review.json';assert not p.exists();p.write_text(json.dumps(qa,indent=2)+'\n',encoding='utf-8');print(json.dumps(dict(reviewed_PNG=16,source_observations_verified=8,all32_PNG_and_SVG_hashes_verified=True,HTML_references=8,new_native_calculation=False)))