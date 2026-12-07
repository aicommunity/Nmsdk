from pathlib import Path
import os,json,shutil
T=Path(os.environ['TEMP']);O=Path('E:/Science-Repo/TimeLearner-Documents/_Maintenance/2026-12-06-storage-cleanup/initial-and-final-readbacks')
files=['tl-cleanup-fleet-final-20261206.json','tl-cleanup-Windows-8-scoped-process-inventory-20261206.json','tl-cleanup-Windows-14-scoped-process-inventory-20261206.json','tl-cleanup-Windows-8-data-cache-inventory-20261206.json','tl-cleanup-Windows-14-data-cache-inventory-20261206.json','tl-cleanup-Windows-8-task-guard-20261206.json','tl-cleanup-Windows-14-task-guard-20261206.json','tl-cleanup-Windows-8-build-cache-deletion-result-20261206.json','tl-cleanup-Windows-14-build-cache-deletion-result-20261206.json','tl-cleanup-Windows-8-build-cache-admission-refusal-20261206.json','tl-cleanup-Windows-14-build-cache-plan-json-budget-refusal-20261206.json']
for n in files:
 assert(T/n).is_file()and not(O/n).exists();shutil.copyfile(T/n,O/n)
print(json.dumps(dict(receipts_added=len(files))))
