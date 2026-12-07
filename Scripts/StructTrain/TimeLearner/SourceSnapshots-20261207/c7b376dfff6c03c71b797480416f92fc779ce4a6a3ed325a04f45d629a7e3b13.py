from pathlib import Path
import base64,hashlib,json
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-measured-count-closed-primary-collection-s1';o=b/'jobs'/c.name
terminal=json.loads((c/'terminal.json').read_bytes());assert terminal['primary_collection_complete'] and terminal['all_processes_closed']
metadata=json.loads((o/'collection-result.json').read_bytes());assert metadata['archive_sha256']=='3012c1aba5cabcccc5e19b4ca569a12d18906fe214e532ebecc04ec47a77c77e'
p=Path(metadata['archive_path']);raw=p.read_bytes();assert len(raw)==46842204 and hashlib.sha256(raw).hexdigest()==metadata['archive_sha256']
bundle=Path(metadata['bundle_path']).read_bytes();assert len(json.loads(bundle)['members'])==3135
print(json.dumps(dict(metadata=metadata,bundle_base64=base64.b64encode(bundle).decode(),archive_base64=base64.b64encode(raw).decode(),collection_terminal=terminal,collection_process=json.loads((c/'process-result.json').read_bytes()))))
