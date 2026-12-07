import pathlib,subprocess,json,hashlib,io,tarfile,os,time,traceback
base=pathlib.Path('/media/user/Data/TimeLearnerRefactor');out=base/'readbacks/s03-dataset-clock-temporal-fixed-b6-a1';out.mkdir(exist_ok=False)
source=base/'source-dataset-clock-report-fixed-b6-a1';primary=base/'report-inputs/s03-dataset-clock-lifecycle-normal-b6';cache=base/'report-cache/s03-dataset-clock-fixed-b6-a1';repo=base/'source-capacitance-temporal-report-a1';root='607c2b616d9f222c32381ae20cd87d62154a5295';proof='91fd3930ba29d0255c9b2cc2a339ebfa8afe7116'
def write(n,v):(out/n).write_text(json.dumps(v,indent=2)+'\n')
def ticks(pid):return pathlib.Path('/proc',str(pid),'stat').read_text().rsplit(') ',1)[1].split()[19]
write('owned-supervisor.json',{'pid':os.getpid(),'start_ticks':ticks(os.getpid())})
def git(*a):return subprocess.check_output(['git','-C',str(repo),*a])
try:
 assert not source.exists() and not primary.exists() and not cache.exists()
 for c in [root,proof]:subprocess.run(['git','-C',str(repo),'fetch','--no-recurse-submodules','https://github.com/aicommunity/Nmsdk.git',c],check=True,capture_output=True)
 raw=git('archive',root,'Scripts/StructTrain/TimeLearner');source.mkdir()
 with tarfile.open(fileobj=io.BytesIO(raw)) as t:
  for m in t.getmembers():
   target=source/m.name;assert source.resolve() in target.resolve().parents
   if m.isdir():target.mkdir(exist_ok=True,parents=True)
   else:assert m.isfile();target.parent.mkdir(exist_ok=True,parents=True);target.write_bytes(t.extractfile(m).read())
 report='Reports/StructTrain/TimeLearner/s03-dataset-clock-lifecycle-normal-b6/'
 bundle=json.loads(git('show',proof+':'+report+'bundle.json'));archive=git('show',proof+':'+report+'primary.tar.gz');assert hashlib.sha256(archive).hexdigest()==bundle['archive_sha256'];primary.mkdir(parents=True)
 with tarfile.open(fileobj=io.BytesIO(archive),mode='r:gz') as t:
  assert {m.name for m in t.getmembers()}==set(bundle['members'])
  for m in t.getmembers():
   assert m.isfile();target=primary/m.name;assert primary.resolve() in target.resolve().parents
   data=t.extractfile(m).read();assert hashlib.sha256(data).hexdigest()==bundle['members'][m.name];target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
 write('request.json',{'renderer_root':root,'primary_commit':proof,'members_verified':len(bundle['members']),'cache':str(cache),'scientific_verdict':None})
 python=base/'plot-venv-a1/bin/python';spec=source/'Scripts/StructTrain/TimeLearner/specs/native-dataset-clock-extended-v1.json'
 args=[str(python),'-m','Scripts.StructTrain.TimeLearner','report',str(spec),'--format','dataset-clock','--artifacts',str(primary/'gate/native-result'),'--output',str(cache)]
 env=dict(os.environ,OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',QT_QPA_PLATFORM='offscreen')
 with (out/'render.log').open('xb') as log:
  p=subprocess.Popen(args,cwd=source,env=env,stdout=log,stderr=subprocess.STDOUT);write('owned-renderer.json',{'pid':p.pid,'start_ticks':ticks(p.pid),'arguments':args});rc=p.wait()
 write('terminal.json',{'execution':'completed','returncode':rc,'cache':str(cache),'png_count':len(list(cache.glob('*/*.png'))),'global_visual_acceptance':False})
 if rc:raise RuntimeError('renderer_returncode:'+str(rc))
except BaseException as e:write('exception.json',{'reason':str(e),'traceback':traceback.format_exc()});raise
