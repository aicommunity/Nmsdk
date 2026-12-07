from pathlib import Path
import json,base64,hashlib,datetime
b=Path('C:/Projects/TimeLearnerWorker');c=b/'artifact-controls/original-Branch-g2-full-primary-df8';terminal=json.loads((c/'supervisor-terminal.json').read_bytes())
assert terminal['execution']=='completed'and terminal['all_processes_closed']and terminal['native_files']==4791
p=Path(terminal['archive']['path']);expected='4f0dfa246c62e0dc9e76a4d835cd20cb019936019dc23ffc365ac4e72c8737bc';total=79506100
assert terminal['archive']['sha256']==expected and p.stat().st_size==total
index=8;offset=index*8388608
before=p.stat()
with p.open('rb')as f:f.seek(offset);raw=f.read(min(8388608,total-offset))
after=p.stat();assert (before.st_size,before.st_mtime_ns)==(after.st_size,after.st_mtime_ns)
assert len(raw)==min(8388608,total-offset)
print(json.dumps(dict(kind='timelearner_closed_archive_transfer_chunk',schema_version=1,index=index,offset=offset,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest(),archive_sha256=expected,total_bytes=total,data_base64=base64.b64encode(raw).decode('ascii'),source_archive_unchanged=True)))
