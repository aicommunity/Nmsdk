from pathlib import Path
import base64,hashlib,json
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-count-new-foil-primary-collection-a1';o=b/'jobs'/c.name
terminal=json.loads((c/'terminal.json').read_bytes());process=json.loads((c/'process-result.json').read_bytes())
assert terminal['primary_collection_complete'] and terminal['all_processes_closed'] and process['all_processes_closed'] and process['execution']=='completed'
metadata=json.loads((o/'collection-result.json').read_bytes());p=Path(metadata['archive_path']);raw=p.read_bytes()
assert len(raw)==1076744 and hashlib.sha256(raw).hexdigest()=='45582bf94b2d01b35e009bef0453d1943839848b24cea17c4851a3373f4ed7c5'
bundle=Path(metadata['bundle_path']).read_bytes();manifest=json.loads(bundle)
assert manifest['archive_sha256']==metadata['archive_sha256'] and len(manifest['members'])==148 and manifest['expanded_bytes']==157799166
print(json.dumps(dict(metadata=metadata,bundle_base64=base64.b64encode(bundle).decode(),
    archive_base64=base64.b64encode(raw).decode(),collection_terminal=terminal,collection_process=process)))
