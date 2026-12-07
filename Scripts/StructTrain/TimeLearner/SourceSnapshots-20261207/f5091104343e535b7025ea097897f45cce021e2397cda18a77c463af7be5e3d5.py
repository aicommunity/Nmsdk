from pathlib import Path
import base64,hashlib,json
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-count-DATA-primary-collection-a1';o=b/'jobs'/c.name
terminal=json.loads((c/'terminal.json').read_bytes());process=json.loads((c/'process-result.json').read_bytes());assert terminal['primary_collection_complete'] and terminal['all_processes_closed'] and process['all_processes_closed'] and process['execution']=='completed'
metadata=json.loads((o/'collection-result.json').read_bytes());p=Path(metadata['archive_path']);raw=p.read_bytes();assert len(raw)==396976 and hashlib.sha256(raw).hexdigest()=='3e177b6b76e0ba6c6e163fbb98327df84f16e313bc5a21300aa60ed91317a66c';bundle=Path(metadata['bundle_path']).read_bytes();assert len(json.loads(bundle)['members'])==94
rest=b/'jobs/windows-count-DATA-primary-restoration-a1/restoration-result.json'
print(json.dumps(dict(metadata=metadata,bundle_base64=base64.b64encode(bundle).decode(),archive_base64=base64.b64encode(raw).decode(),collection_terminal=terminal,collection_process=process,restoration=None if not rest.exists() else json.loads(rest.read_bytes()))))
