from pathlib import Path
import subprocess,os,json,datetime,hashlib
B=Path('/home/user/Nmsdk/Bin');env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0'}
def run(a,data=None):
 p=subprocess.run(['git','-c','core.quotepath=false','-C',str(B)]+a,input=data,capture_output=True,env=env,timeout=35)
 if p.returncode:raise RuntimeError(p.stderr.decode(errors='replace')[-1000:])
 return p.stdout
rev=run(['rev-parse','refs/heads/dendr_timelearner']).decode().strip()
log=run(['log','--since=2026-08-01T00:00:00','--until=2026-11-01T00:00:00','--format=COMMIT%x09%H%x09%aI%x09%s','--name-only',rev,'--','Configs/SpikeSamples/StructTrain']).decode('utf8')
commits=[];requests=[];current=None
for line in log.splitlines():
 if line.startswith('COMMIT\t'):
  _,sha,date,title=line.split('\t',3);current=dict(commit=sha,date=date,title=title);commits.append(current)
 elif current and line.startswith('Configs/SpikeSamples/StructTrain/') and line.lower().endswith('.md'):
  assert '\n' not in line and '\r' not in line,'unsafe_report_path';requests.append(dict(commit=current['commit'],date=current['date'],path=line))
requests=list({(r['commit'],r['path']):r for r in requests}.values());assert 0<len(requests)<20000,'unexpected_report_request_count'
def check(names):
 if not names:return []
 raw=run(['cat-file','--batch-check=%(objectname) %(objecttype) %(objectsize)'],('\n'.join(names)+'\n').encode());lines=raw.decode('utf8').splitlines();assert len(lines)==len(names),'cat_file_header_count'
 return [None if x.endswith(' missing') else x.split() for x in lines]
checks=check([r['commit']+':'+r['path'] for r in requests]);missing=[i for i,c in enumerate(checks) if c is None];fallback=check([requests[i]['commit']+'^:'+requests[i]['path'] for i in missing])
for i,c in zip(missing,fallback):
 if c is not None:checks[i]=c;requests[i]['snapshot_kind']='parent_before_removal';requests[i]['snapshot_commit']=run(['rev-parse',requests[i]['commit']+'^']).decode().strip()
for r,c in zip(requests,checks):
 r.setdefault('snapshot_kind','commit');r.setdefault('snapshot_commit',r['commit'])
 if c is None:r['availability']='missing';continue
 assert c[1]=='blob','report_not_blob';r.update(blob=c[0],bytes=int(c[2]),availability='Git_blob')
by_blob={r['blob']:r['bytes'] for r in requests if 'blob'in r};admitted={h:n for h,n in by_blob.items() if n<=256*1024};assert 0<sum(admitted.values())<20*1024**2,'report_body_total_budget'
raw=run(['cat-file','--batch'],('\n'.join(admitted)+'\n').encode());pos=0;bodies=[]
for expected,n in admitted.items():
 end=raw.index(b'\n',pos);head=raw[pos:end].decode().split();assert head==[expected,'blob',str(n)],'batch_blob_header';start=end+1;body=raw[start:start+n];assert raw[start+n:start+n+1]==b'\n','batch_blob_terminator';pos=start+n+1
 assert hashlib.sha1(b'blob '+str(n).encode()+b'\0'+body).hexdigest()==expected,'Git_blob_SHA1'
 try:text=body.decode('utf-8-sig');encoding='utf-8-sig'
 except UnicodeDecodeError:text=body.decode('cp1251');encoding='cp1251'
 bodies.append(dict(blob=expected,bytes=n,sha256=hashlib.sha256(body).hexdigest(),encoding=encoding,text=text))
assert pos==len(raw),'batch_extra_output'
result=dict(kind='timelearner_AugOct_historical_Bin_report_versions_readonly_collection',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),host='Elder',repository=str(B),revision=rev,read_only=True,no_lazy_fetch=True,log_sha256=hashlib.sha256(log.encode()).hexdigest(),commits=commits,versions=requests,unique_bodies=bodies,not_read_over_budget=[dict(blob=h,bytes=n) for h,n in by_blob.items() if h not in admitted],source_links_not_runtime_provenance=True,new_Native_calls=0)
import base64,zlib
output=json.dumps(result,ensure_ascii=False).encode('utf8');assert len(output)<64*1024**2,'collector_raw_result_budget'
packed=zlib.compress(output,6);assert len(packed)<8*1024**2,'collector_compressed_result_budget'
print(json.dumps(dict(kind='compressed_readonly_Git_report_collection',encoding='zlib_base64',bytes=len(output),sha256=hashlib.sha256(output).hexdigest(),compressed_bytes=len(packed),compressed_sha256=hashlib.sha256(packed).hexdigest(),versions=len(requests),unique_bodies=len(bodies),payload=base64.b64encode(packed).decode())))
