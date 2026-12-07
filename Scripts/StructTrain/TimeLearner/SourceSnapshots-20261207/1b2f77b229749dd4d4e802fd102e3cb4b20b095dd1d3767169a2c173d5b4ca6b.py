from pathlib import Path
import base64,hashlib,json
b=Path('C:/Projects/TimeLearnerWorker');c=b/'controls/windows-count-calibration-and-decision-primary-collection-a2';o=b/'jobs'/c.name
terminal=json.loads((c/'terminal.json').read_bytes());assert terminal['primary_collection_complete'] and terminal['all_processes_closed'];process=json.loads((c/'process-result.json').read_bytes());assert process['all_processes_closed'] and process['execution']=='completed'
metadata=json.loads((o/'collection-result.json').read_bytes());assert metadata['archive_sha256']=='43d3d9016b839bc8b9b560c3469e6a2ff3b04e47fc8fac5b7c461e19d737426d'
p=Path(metadata['archive_path']);raw=p.read_bytes();assert len(raw)==69683268 and hashlib.sha256(raw).hexdigest()==metadata['archive_sha256'];bundle=Path(metadata['bundle_path']).read_bytes();assert len(json.loads(bundle)['members'])==219
cal=b/'controls/windows-count-stopped-threshold-a1';a=json.loads((cal/'independent-audit.json').read_bytes());m=a['native_evidence']['metrics'];baseline=json.loads((b/'controls/windows-count-stopped-baseline-a1/independent-audit.json').read_bytes())['native_evidence']['metrics'];threshold=json.loads((cal/'proposal.json').read_bytes())
print(json.dumps(dict(metadata=metadata,bundle_base64=base64.b64encode(bundle).decode(),archive_base64=base64.b64encode(raw).decode(),collection_terminal=terminal,collection_process=process,baseline_model_revision=baseline['model_revision'],recognition_model_revision=m['model_revision'],threshold_proposal=threshold,actual_counts=m['pooled_counts'])))
