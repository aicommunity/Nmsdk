from tl_remote_api_20261130 import *
w=(T/'Elder-ClassicRs-pair-independent-reader4-20261130-r2-controls/worker.py').read_text('utf8');w=w.replace('import datetime,gc,hashlib,json,os,shutil,subprocess,sys,threading,time,traceback','import datetime,gc,hashlib,io,json,os,shutil,subprocess,sys,threading,time,traceback,unittest');start=w.index(" R=previous/'restored-primary';");end=w.index('except BaseException as e:',start)
w=w[:start]+r''' source=previous/'restored-figures/report';os.environ['TIMELEARNER_TRIAL_FIGURE_REPORT']=str(source);stream=io.StringIO();suite=unittest.defaultTestLoader.loadTestsFromName('Scripts.StructTrain.TimeLearner.tests.test_scientific_trial_source_links');result=unittest.TextTestRunner(stream=stream,verbosity=2).run(suite);tests=dict(testsRun=result.testsRun,skipped=len(result.skipped),errors=len(result.errors),failures=len(result.failures),successful=result.wasSuccessful(),log=stream.getvalue(),real_archived_fixture=str(source));write(O/'source-link-tests.json',tests);assert tests['testsRun']==3 and tests['successful']and not tests['skipped'];R=O/'report';R.mkdir();source_records={}
 for folder,dirs,names in os.walk(source):
  for name in names:
   path=Path(folder)/name;relative=path.relative_to(source);destination=R/relative;destination.parent.mkdir(parents=True,exist_ok=True);assert not path.is_symlink();source_records[relative.as_posix()]=file_record(path)
   if name in ['index.html','manifest.json']:shutil.copyfile(path,destination)
   else:os.link(path,destination)
 from Scripts.StructTrain.TimeLearner.publications.plot_algorithm_trials import _index
 changed=[]
 for group in ['cadence','new-foils']:
  folder=R/('figures-'+group);manifest=load(folder/'manifest.json');old=load(source/('figures-'+group)/'manifest.json');manifest['html_viewer']=_index(folder,manifest['figures'],observation_root=R/('prepared-'+group));assert {k:v for k,v in manifest.items()if k!='html_viewer'}=={k:v for k,v in old.items()if k!='html_viewer'};(folder/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2,allow_nan=False)+chr(10),'utf8');changed.extend([(folder/name).relative_to(R).as_posix()for name in ['index.html','manifest.json']]);guard()
 from html.parser import HTMLParser
 from urllib.parse import urlsplit,unquote
 class Links(HTMLParser):
  def __init__(self):super().__init__();self.links=[]
  def handle_starttag(self,tag,attrs):
   self.links.extend(value for key,value in attrs if key in ['href','src']and value)
 checked=0
 for path in R.rglob('*.html'):
  parser=Links();parser.feed(path.read_text('utf8'))
  for raw in parser.links:
   link=urlsplit(raw)
   if link.scheme or link.netloc or not link.path:continue
   resolved=(path.parent/unquote(link.path)).resolve(strict=True);assert resolved.is_relative_to(R.resolve());checked+=1
 for name,record in source_records.items():
  assert file_record(source/name)==record
  if name not in changed:
   actual=file_record(R/name);assert all(actual[k]==record[k]for k in ['size','sha256'])
 assert len(changed)==4 and not errors and _source_snapshot(A,q['actor_commit'])==before;proof=dict(kind='timelearner_closed_gallery_source_link_correction',schema_version=1,source_catalogue=catalogues['figures']['record'],restoration=restorations['figures'],regression_tests=file_record(O/'source-link-tests.json'),Soma_trials=283,LT_trials=283,only_changed_files=changed,all_other_file_bytes_preserved=True,all_local_HTML_links_verified=checked,classification_recomputed=False,manual_visual_QA_complete=False,new_native_model_calls=0,source_commit=q['actor_commit'],scientific_verdict=None);write(O/'correction.json',proof);files={'producer/worker.py':C/'worker.py','producer/request.json':C/'request.json','correction.json':O/'correction.json','source-link-tests.json':O/'source-link-tests.json'}
 for path in R.rglob('*'):
  if path.is_file():files['report/'+path.relative_to(R).as_posix()]=path
 body=create_native_bundle(files,O/'bundle',dictionary_bytes=8*1024**2,deduplicate_content=True);receipt=dict(kind='timelearner_Win8_all33_temporal_report_source_links_corrected',schema_version=1,bundle=store(O/'bundle/bundle.json',arc),primary=store(O/'bundle/primary.tar.xz',arc),members=len(files),expanded_bytes=body['expanded_bytes'],source_catalogue=catalogues['figures']['record'],source_commit=q['actor_commit'],Soma_trials=283,LT_trials=283,regression_tests=3,HTML_local_links_verified=checked,all_scientific_figure_and_observation_bytes_preserved=True,old_failed_report_preserved=True,manual_visual_QA_complete=False,independent_new_report_restore_pending=True,new_native_model_calls=0,scientific_verdict=None);friendly=arc/'experiments/2026-11-30'/(q['job_id']+'.json');raw=(json.dumps(receipt,ensure_ascii=False,indent=2,allow_nan=False)+chr(10)).encode('utf8');friendly.write_bytes(raw);prior=None
 for attempt in range(6):
  try:
   record=file_record(friendly);assert record['size']==len(raw)and record['sha256']==hashlib.sha256(raw).hexdigest()
   if record==prior:break
   prior=record
  except(OSError,RuntimeError,ValueError):prior=None
  time.sleep(2)
 else:raise RuntimeError('owned_corrected_report_catalogue_not_settled')
 write(O/'terminal.json',dict(execution='completed',catalogue=record,receipt=receipt,local_viewer=str(R/'index.html'),new_native_model_calls=0,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat()))
'''+w[end:];j='Win8-all33-temporal-report-source-links-fixed4-20261130';D=T/(j+'-controls');assert not D.exists();D.mkdir();ast.parse(w,feature_version=(3,10));(D/'worker.py').write_text(w,'utf8');q=json.loads((T/'Win8-all33-temporal-report-independent-reader4-20261130-controls/request.json').read_bytes());q.update(job_id=j,unit='timelearner-'+j,actor='/home/user/Nmsdk-experiments/operators/source-links-66a869be4-20261130',actor_commit='66a869be4622363cc57ba444b81cf61b89010be1',previous_reader='Win8-all33-temporal-report-independent-reader4-20261130',previous_failure_preserved=True,maximum_output_bytes=2*1024**3,worker_sha256=hashlib.sha256((D/'worker.py').read_bytes()).hexdigest());(D/'request.json').write_text(json.dumps(q,indent=2)+chr(10),'utf8');print(control_dispatch('4',q['base'],j,D,memory=7*1024**3,wall=19000))
