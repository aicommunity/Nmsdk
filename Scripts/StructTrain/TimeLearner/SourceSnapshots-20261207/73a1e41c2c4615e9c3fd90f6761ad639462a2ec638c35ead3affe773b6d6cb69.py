from pathlib import Path
import base64,hashlib,json
b=Path('C:/Projects/TimeLearnerWorker');name='windows-measured-count-DATA-primary-collection-z1';c=b/'controls'/name;o=b/'jobs'/name
terminal=json.loads((c/'terminal.json').read_bytes());process=json.loads((c/'process-result.json').read_bytes());assert terminal['primary_collection_complete']and process['all_processes_closed']and process['execution']=='completed'
metadata=json.loads((o/'collection-result.json').read_bytes());raw=Path(metadata['archive_path']).read_bytes();assert len(raw)==399036 and hashlib.sha256(raw).hexdigest()=='3c7f742428f76cb39a77e2466a498ce453d44245a3ae4d114a1280b8702973d2'
bundle=Path(metadata['bundle_path']).read_bytes();assert len(json.loads(bundle)['members'])==94
print(json.dumps(dict(metadata=metadata,bundle_base64=base64.b64encode(bundle).decode(),archive_base64=base64.b64encode(raw).decode(),collection_terminal=terminal,collection_process=process)))
