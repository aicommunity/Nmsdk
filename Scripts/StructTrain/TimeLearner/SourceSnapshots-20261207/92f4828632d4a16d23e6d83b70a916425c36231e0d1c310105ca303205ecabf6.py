from pathlib import Path
import os,json,shutil,hashlib
T=Path(os.environ['TEMP']);O=Path('E:/Science-Repo/TimeLearner-Documents/_Maintenance/2026-12-06-storage-cleanup');Q=O/'initial-and-final-readbacks';assert not Q.exists();Q.mkdir()
names=['tl-cleanup-local-Git-inventory-20261206.json','tl-cleanup-local-sizes-20261206.json','tl-cleanup-worktrees-removed-20261206.json','tl-cleanup-retired-worktree-delete-plan-20261206.json','tl-cleanup-documents-cache-deletion-result-20261206.json','tl-cleanup-documents-render-deletion-result-20261206.json','tl-cleanup-keepers-verified-20261206.json','tl-cleanup-fleet-20261206.json','tl-cleanup-server-11-inventory-20261206.json','tl-cleanup-server-12-inventory-20261206.json','tl-cleanup-server-4-inventory-20261206.json','tl-cleanup-M40-quick-inventory-20261206.json','tl-cleanup-M40-static-cache-deletion-result-20261206.json','tl-cleanup-Elder-static-cache-deletion-result-20261206.json','tl-cleanup-11-readback-cache-deletion-result-20261206.json','tl-cleanup-4-readback-cache-deletion-result-20261206.json','tl-cleanup-12-readback-cache-deletion-result-20261206.json','tl-cleanup-Windows-8-inventory-20261206.json','tl-cleanup-Windows-14-inventory-20261206.json']
rows=[]
for n in names:
 p=T/n;assert p.is_file();raw=p.read_bytes();assert len(raw)<32*1024**2
 with(Q/n).open('xb')as f:f.write(raw)
 rows.append(dict(path=n,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))
(Q/'inventory.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
print(json.dumps(dict(receipts=len(rows),total_bytes=sum(r['bytes']for r in rows))))
