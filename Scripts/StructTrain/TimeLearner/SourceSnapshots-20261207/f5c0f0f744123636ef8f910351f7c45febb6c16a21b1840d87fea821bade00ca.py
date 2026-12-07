from tl_remote_api_20261130 import *
w=(T/'Elder-ClassicRs-pair-independent-reader4-20261130-controls/worker.py').read_text('utf8');start=w.index(" R=O/'restored-primary';");end=w.index('except BaseException as e:',start)
w=w[:start]+r''' R=O/'restored-figures/report';figures=[]
 for group,expected in [('cadence',256),('new-foils',27)]:
  folder=R/('figures-'+group);manifest=load(folder/'manifest.json');assert manifest['kind']=='timelearner_scientific_trial_figures'and manifest['schema_version']==1 and len(manifest['figures'])==expected and manifest['visually_reviewed']is False
  for row in manifest['figures']:
   assert row['complete_heading_within_image']and row['data_rescaled']is False and row['positive_full_view']['full_observation_window']and row['positive_full_view']['late_positive_lobes_retained']
   for rec in row['files']+row['positive_full_view']['files']:
    p=folder/rec['name'];assert p.is_relative_to(folder);r=file_record(p);assert r['size']==rec['bytes']and r['sha256']==rec['sha256']
  figures.extend(manifest['figures'])
 soma_ids={r['trial_id']for r in figures};assert len(soma_ids)==len(figures)==283;lt=[];reports=list(R.glob('LT-*.json'));assert len(reports)==33
 for p in reports:
  report=load(p);assert report['all_declared_trials_rendered']and report['all_observations_complete']and report['native_observations_changed']is False and report['visual_acceptance_complete']is False
  for row in report['trials']:
   assert row['observation_complete']and row['observation_valid'];folder=R/p.stem/row['folder']
   for view in row['views']:
    assert view['downsampling']is False and view['png_width']>=1920
    for name in view['files']:assert(folder/name).is_file()
   lt.append(row['trial_id'])
 assert len(lt)==283 and len(set(lt))==283 and set(lt)==soma_ids
 from html.parser import HTMLParser
 from urllib.parse import urlsplit,unquote
 class Links(HTMLParser):
  def __init__(self):super().__init__();self.links=[]
  def handle_starttag(self,tag,attrs):
   for key,value in attrs:
    if key in ['href','src']and value:self.links.append(value)
 checked=0
 for p in R.rglob('*.html'):
  parser=Links();parser.feed(p.read_text('utf8'))
  for raw in parser.links:
   link=urlsplit(raw)
   if link.scheme or link.netloc or not link.path:continue
   target=(p.parent/unquote(link.path)).resolve(strict=True);assert target.is_relative_to(R.resolve());checked+=1
 guard();assert _source_snapshot(A,q['actor_commit'])==before;report=dict(kind='timelearner_Win8_all33_temporal_report_independent_reader',schema_version=1,source_catalogues=catalogues,restorations=restorations,Soma_trials=283,LT_trials=283,conditions=33,HTML_local_links_verified=checked,all_figure_file_records_verified=True,all_observation_ID_sets_match=True,manual_visual_QA_complete=False,classification_recomputed=False,new_native_model_calls=0,scientific_verdict=None);write(O/'report.json',report);files={'reader/report.json':O/'report.json','producer/request.json':C/'request.json','producer/worker.py':C/'worker.py','reader/restoration-figures.json':O/'restoration-figures.json'};body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);receipt=dict(kind=report['kind'],schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_catalogue=catalogues['figures']['record'],archive_members_verified=restorations['figures']['archive_members_verified'],Soma_trials=283,LT_trials=283,HTML_local_links_verified=checked,manual_visual_QA_complete=False,new_native_model_calls=0,scientific_verdict=None);friendly=arc/'experiments/2026-11-30'/(q['job_id']+'.json');raw=(json.dumps(receipt,ensure_ascii=False,indent=2,allow_nan=False)+chr(10)).encode('utf8');friendly.write_bytes(raw);previous=None
 for attempt in range(6):
  try:
   record=file_record(friendly);assert record['size']==len(raw)and record['sha256']==hashlib.sha256(raw).hexdigest()
   if record==previous:break
   previous=record
  except(OSError,RuntimeError,ValueError):previous=None
  time.sleep(2)
 else:raise RuntimeError('owned_reader_catalogue_not_settled')
 write(O/'terminal.json',dict(execution='completed',catalogue=record,receipt=receipt,new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
'''+w[end:];j='Win8-all33-temporal-report-independent-reader4-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=json.loads((T/'ClassicRs-candidate-fourth-reset-independent-reader4-20261130-controls/request.json').read_bytes());q.update(job_id=j,unit='timelearner-'+j,catalogues={'figures':dict(relative='experiments/2026-11-30/ClassicNsGen-Win8-all33-Soma-LT-report-publication-20261130.json',sha256='3dfc560142afab218e77ede4e75f643a27b7a4de2d7f5e7b9fbb35fa86a40665')},maximum_output_bytes=2*1024**3,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(control_dispatch('4',q['base'],j,D,memory=7*1024**3,wall=19000))
