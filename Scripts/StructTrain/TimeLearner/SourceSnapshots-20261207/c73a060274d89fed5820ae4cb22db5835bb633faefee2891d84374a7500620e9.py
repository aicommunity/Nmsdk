import subprocess,json,hashlib,tarfile,io
c=__import__('sys').argv[1];p='Reports/StructTrain/TimeLearner/'+__import__('sys').argv[2]+'/'
def read(n):return subprocess.check_output(['git','show',c+':'+p+n])
s=json.loads(read('SHA256SUMS.json'))
for n,h in s.items():assert hashlib.sha256(read(n)).hexdigest()==h,n
b=json.loads(read('bundle.json'));raw=read('primary.tar.gz');assert hashlib.sha256(raw).hexdigest()==b['archive_sha256']
with tarfile.open(fileobj=io.BytesIO(raw),mode='r:gz') as t:
 ms=t.getmembers();assert {m.name for m in ms}==set(b['members'])
 for m in ms:assert m.isfile() and hashlib.sha256(t.extractfile(m).read()).hexdigest()==b['members'][m.name],m.name
print(json.dumps({'members_verified':len(ms),'compressed_bytes':len(raw),'statuses':b['statuses'],'acceptance_status':b['acceptance_status']}))
