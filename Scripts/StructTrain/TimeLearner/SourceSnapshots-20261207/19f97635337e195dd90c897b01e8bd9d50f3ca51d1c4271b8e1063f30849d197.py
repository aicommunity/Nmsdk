from pathlib import Path
import os,time,json,subprocess,sys
T=Path(os.environ['TEMP']);P=Path('E:/Science-Repo/TimeLearner-Documents/_Maintenance/2026-12-06-storage-cleanup/document-support-external-verification.json');end=time.monotonic()+1800
while True:
 if P.is_file():
  try:r=json.loads(P.read_bytes())
  except json.JSONDecodeError:r={}
  if r.get('all_archive_members_verified')and r.get('member_files')==19653:break
 assert time.monotonic()<end,'waiting_for_external_archive_verification_deadline'
 time.sleep(2)
print('M40 archive verified; retiring only reviewed source support copies',flush=True)
for name in ['tl_retire_archived_document_support_20261206.py','tl_move_document_working_root_20261206.py']:
 p=subprocess.run([sys.executable,'-X','utf8','-I','-B',str(T/name)])
 assert p.returncode==0,(name,p.returncode)
print('Document cleanup and relocation completed',flush=True)
