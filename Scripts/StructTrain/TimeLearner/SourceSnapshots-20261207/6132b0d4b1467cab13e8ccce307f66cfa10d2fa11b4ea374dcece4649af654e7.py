from pathlib import Path
import sys,os,json,subprocess,hashlib,copy,ast
T=Path(os.environ['TEMP']).resolve();R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');p=R/'Docs/StructTrain/TimeLearner/Core12GalleryDeclaration-20261203.json';d=json.loads(p.read_bytes());assert not any(r['state']=='dispatched'for r in d['cases']);head=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip();worker=subprocess.check_output(['git','-C',str(R),'show',head+':Scripts/StructTrain/TimeLearner/linux_prepared_gallery_renderer.py']);renderer=subprocess.check_output(['git','-C',str(R),'show',head+':Scripts/StructTrain/TimeLearner/publications/plot_algorithm_trials.py']);ast.parse(worker);ast.parse(renderer)
d['layout_generation']=2;d['source_code_commit']=head;d['initial_generation_summary']={'models_rendered':5,'models_published':4,'selected_target_images_inspected':8,'axis_label_crop_found':True,'raw_observations_repeated':False};d['layout_correction']={'root_commit':head,'export_bbox':'tight','padding_inches':.06,'data_changed':False,'original_caches_retained':True}
for i,r in enumerate(d['cases']):
 old=copy.deepcopy(r);q=copy.deepcopy(r['request']);q['job_id']+='-r2';q['unit']='timelearner-'+q['job_id'];q['source_commit']=head;q['worker_sha256']=hashlib.sha256(worker).hexdigest();q['renderer_sha256']=hashlib.sha256(renderer).hexdigest();d['cases'][i]={'case_id':r['case_id'],'request':q,'state':'declared_not_started','prior_attempts':[old]}
p.write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n','utf8')
p=T/'tl-advance-core12-galleries-20261203.py';s=p.read_text('utf8');start=s.index("row=remaining[0];q=row['request'];D=T/");end=s.index("(D/'request.json').write_text",start)
replacement="""row=remaining[0];q=row['request'];D=T/(q['job_id']+'-controls');assert not D.exists();D.mkdir()
import subprocess,hashlib
for name,key,path in [('worker.py','worker_sha256','Scripts/StructTrain/TimeLearner/linux_prepared_gallery_renderer.py'),('renderer.py','renderer_sha256','Scripts/StructTrain/TimeLearner/publications/plot_algorithm_trials.py')]:
 raw=subprocess.check_output(['git','-C',str(R),'show',q['source_commit']+':'+path]);assert hashlib.sha256(raw).hexdigest()==q[key];ast.parse(raw);(D/name).write_bytes(raw)
"""
s=s[:start]+replacement+s[end:];needle="remaining=[next(r for r in d['cases']if r['case_id']==name)";i=s.index(needle);s=s[:i]+"if '--case' in sys.argv:\n desired=sys.argv[sys.argv.index('--case')+1];assert desired in priority;priority=[desired]+[x for x in priority if x!=desired]\n"+s[i:];ast.parse(s);p.write_text(s,'utf8')
