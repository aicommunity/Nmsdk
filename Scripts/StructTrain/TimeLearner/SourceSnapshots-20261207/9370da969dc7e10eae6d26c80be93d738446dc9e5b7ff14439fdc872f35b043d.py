from pathlib import Path
import base64,hashlib,json
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-count-closed-primary-collection-a1';o=b/'jobs'/c.name
terminal=json.loads((c/'terminal.json').read_bytes());assert terminal['primary_collection_complete'] and terminal['all_processes_closed']
metadata=json.loads((o/'collection-result.json').read_bytes());assert metadata['archive_sha256']=='ead9ece2ef1b47f64ead31aace912e8e743ef3b0929dd00c602ca14564ae42ca'
p=Path(metadata['archive_path']);raw=p.read_bytes();assert len(raw)==46751168 and hashlib.sha256(raw).hexdigest()==metadata['archive_sha256']
bundle=Path(metadata['bundle_path']).read_bytes();assert len(json.loads(bundle)['members'])==3118
print(json.dumps(dict(metadata=metadata,bundle_base64=base64.b64encode(bundle).decode(),archive_base64=base64.b64encode(raw).decode(),collection_terminal=terminal,collection_process=json.loads((c/'process-result.json').read_bytes()))))
