import pathlib,subprocess,json,os,hashlib,tarfile,io,shutil,time,traceback
base=pathlib.Path('/media/user/Data/TimeLearnerRefactor');repo=base/'source-legacy-completed-replay-asan-a1';out=base/'readbacks/s03-integrated163-temporal-cache-m40-a1';out.mkdir(exist_ok=False)
def write(n,v):(out/n).write_text(json.dumps(v,indent=2)+'\n')
write('owned-supervisor.json',{'pid':os.getpid(),'start_ticks':pathlib.Path('/proc/self/stat').read_text().rsplit(') ',1)[1].split()[19]})
try:
 assert shutil.disk_usage(base).free>5*1024**3
 assert subprocess.check_output(['git','-C',str(repo),'rev-parse','HEAD'],text=True).strip()=='b1787ca05f678c690aebc54221a1c0f0681eafbd'
 previous=json.loads((base/'readbacks/s03-native-trace-report-cache-m40-a1/owned-report.json').read_text());p=pathlib.Path('/proc',str(previous['pid']));assert not p.exists() or (p/'stat').read_text().rsplit(') ',1)[1].split()[0]=='Z'
 with (out/'fetch.log').open('xb') as log:subprocess.run(['git','-C',str(repo),'fetch','--no-recurse-submodules','https://github.com/aicommunity/Nmsdk.git','3cc20c1449d67b443e440a09b474d6b0eb54b15a'],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=300)
 pre='3cc20c1449d67b443e440a09b474d6b0eb54b15a:Reports/StructTrain/TimeLearner/s04-s07-combined-normal-a1/';get=lambda n:subprocess.check_output(['git','-C',str(repo),'show',pre+n]);sums=json.loads(get('SHA256SUMS.json'))
 for n,h in sums.items():assert hashlib.sha256(get(n)).hexdigest()==h,n
 bundle=json.loads(get('bundle.json'));raw=get('primary.tar.gz');assert hashlib.sha256(raw).hexdigest()==bundle['archive_sha256'];a=tarfile.open(fileobj=io.BytesIO(raw));assert set(a.getnames())==set(bundle['members']);inputs=base/'report-inputs/s04-s07-integrated163-normal-a1';inputs.mkdir(parents=True,exist_ok=False)
 for member in a:
  name=member.name;raw=a.extractfile(member).read();assert hashlib.sha256(raw).hexdigest()==bundle['members'][name]
  if name.startswith('native163/result/'):
   relative=pathlib.Path(name).relative_to('native163/result');assert not relative.is_absolute() and '..' not in relative.parts;p=inputs/relative;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(raw)
 report=base/'report-cache/s04-s07-integrated163-normal-a1';assert not report.exists();args=[str(base/'plot-venv-a1/bin/python'),'-m','Scripts.StructTrain.TimeLearner','report','--format','native-test-run',str(repo/'Scripts/StructTrain/TimeLearner/specs/integrated-wall-search-report-v2.json'),'--artifacts',str(inputs),'--output',str(report)]
 write('request.json',{'arguments':args,'source_worker':'Elder normal','render_worker':'M40','primary_git_commit':'3cc20c1449d67b443e440a09b474d6b0eb54b15a','report_driver':'b1787ca05f678c690aebc54221a1c0f0681eafbd','wall_seconds':7200,'recorded_probes':407,'untraced_packets':6,'raw_reset_plots':'separate; not covered by this probe renderer','scientific_verdict':None})
 start=time.monotonic()
 with (out/'stdout.log').open('xb') as so,(out/'stderr.log').open('xb') as se:
  p=subprocess.Popen(args,cwd=repo,stdout=so,stderr=se,start_new_session=True);write('owned-report.json',{'pid':p.pid,'start_ticks':pathlib.Path('/proc',str(p.pid),'stat').read_text().rsplit(') ',1)[1].split()[19]})
  try:rc=p.wait(timeout=7200)
  except subprocess.TimeoutExpired:p.kill();rc=p.wait();write('timeout.json',{'reason':'report_wall_budget','returncode':rc});raise
 write('terminal.json',{'execution':'completed' if rc==0 else 'process_error','returncode':rc,'elapsed_wall_seconds':time.monotonic()-start,'report_manifest_present':(report/'manifest.json').exists(),'scientific_verdict':None});assert rc==0,rc
except BaseException as e:
 write('exception.json',{'reason':str(e),'traceback':traceback.format_exc()});raise
