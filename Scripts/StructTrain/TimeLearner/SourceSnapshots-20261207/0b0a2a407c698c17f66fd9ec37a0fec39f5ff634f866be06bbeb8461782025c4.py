from pathlib import Path
import datetime,hashlib,json
b=Path('C:/Projects/TimeLearnerWorker/report-cache/Classic-policy4-heldout-eight-dm5')
rows=[]
for trial in range(8):
    for soma in range(1,5):
        folder=b/f'trial-{trial:04d}-soma-{soma:03d}'
        for leaf in ['overview.png','positive-lobe-detail/overview.png']:
            p=folder/leaf
            if p.is_file():
                before=p.stat();raw=p.read_bytes();after=p.stat()
                if (before.st_size,before.st_mtime_ns)!=(after.st_size,after.st_mtime_ns):continue
                if not raw.startswith(b'\x89PNG\r\n\x1a\n') or not raw.endswith(b'\x00\x00\x00\x00IEND\xaeB`\x82'):continue
                rows.append(dict(trial=trial,soma=soma,leaf=leaf,path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
print(json.dumps(dict(observed_host_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                     available_finished_overviews=rows,whole_report_complete=(b/'manifest.json').exists(),
                     final_archive_binding_pending=True,visual_acceptance_complete=False)))
