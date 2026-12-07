from pathlib import Path
import os,json,hashlib,datetime,subprocess,shutil
T=Path(os.environ['TEMP']);S=Path('E:/Science-Repo/TimeLearner-Documents');D=Path('E:/OneDrive/Science/AI/AIMI/Doktorat-TimeLearner');O=S/'_Maintenance/2026-12-06-storage-cleanup'
assert S.resolve(strict=True)==S and D.resolve(strict=True)==D and S!=D and S.parent==Path('E:/Science-Repo')and D.parent==Path('E:/OneDrive/Science/AI/AIMI')
assert not any(p.is_symlink()or p.is_junction()for p in(S,D,*S.parents,*D.parents))
assert os.stat(S).st_dev==os.stat(D).st_dev
assert not list(D.iterdir()),'destination_not_empty'
assert json.loads((O/'document-support-retirement-result.json').read_bytes())['editable_documents_verified_unchanged']==167
receipt=json.loads((O/'document-support-external-verification.json').read_bytes());assert receipt['all_archive_members_verified']
# All editable versions, including comments, remain untouched.
editable=json.loads((O/'editable-documents-preserved.json').read_bytes())

def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  a=os.fstat(f.fileno())
  for b in iter(lambda:f.read(1024**2),b''):h.update(b)
  z=os.fstat(f.fileno())
 assert(a.st_ino,a.st_size,a.st_mtime_ns)==(z.st_ino,z.st_size,z.st_mtime_ns)
 return h.hexdigest(),a.st_size
for r in editable:assert sha(S/r['path'])==(r['sha256'],r['bytes']),r['path']
guide=S/'CURRENT-REPORTS.ru.md';assert not guide.exists()
guide.write_text('''# Научные отчёты TimeLearner\n\nРабочая папка с06.12.2026 — E:/OneDrive/Science/AI/AIMI/Doktorat-TimeLearner.\nОбновлять следующие выпуски прямо здесь.\n\n- [Финальный Classic,77 страниц](2026-12-05-revision7-final-r1/docx/TimeLearnerClassicAlgorithms.ru.docx).\n- [Финальный Branch,71 страница](2026-12-05-revision7-final-r1/docx/TimeLearnerBranchAlgorithms.ru.docx).\n\nВсе167 редактируемых версий, включая ваши комментарии, сохранены побайтно.\nТекущие v7 authoring assets и полный переносимый пакет v7 остаются здесь.\nПеренос не является новой редакцией научных отчётов. Старые абсолютные пути\nв исходных manifests/recipes описывают прежнее размещение и не переписаны.\n\nИсторические вспомогательные материалы сохранены на4-ТБ M40. Запись:\n`/media/user/Data/Nmsdk-StructTrainExpArchive/maintenance/2026-12-06/document-support-local-consolidation-a1.json`.\nЛокальные refs и полный список файлов находятся в\n`_Maintenance/2026-12-06-storage-cleanup`.\nФайл `document-support.tar.xz.archive.json` задаёт SHA, размер и объект архива;\n`document-support-external-verification.json` подтверждает проверку всех19653\nmembers на M40. В архиве `support-inventory.json` перечисляет исходные\nотносительные пути, размеры и SHA, а payload расположен под `files/`.\n\nДля восстановления сначала проверить ссылку штатным\n`Scripts.StructTrain.TimeLearner.external_archive verify`, затем\n`materialize` в новый cache-файл. Проверенный tar.xz раскрывать в отдельную\nпапку: обычные файлы и backward hard links относятся только к `files/`.\nПереносить из неё только нужные относительные пути; существующие документы\nи комментарии не перезаписывать. Исходные данные экспериментов находятся\nв основном архиве M40 и, для ранее размещённого переполнения, в проверенном\n`/mnt/disk2tb/Nmsdk-StructTrainExpData`; новая папка OneDrive не заменяет архив.\n\nБайты файлов, очистка и отображение старого корня в новый зафиксированы\nв `_Maintenance/2026-12-06-storage-cleanup`. Новые heavy binary в Git не добавлять.\n''',encoding='utf8')
rows=[]
for base,ds,fs in os.walk(S,followlinks=False):
 for n in ds:
  p=Path(base)/n;assert not p.is_symlink()and not p.is_junction()
 for n in fs:
  p=Path(base)/n;assert not p.is_symlink()and not p.is_junction();h,size=sha(p);rows.append(dict(path=p.relative_to(S).as_posix(),sha256=h,bytes=size))
manifest=dict(kind='TimeLearner_document_working_root_relocation',schema_version=1,old_root=str(S),new_root=str(D),files=rows,editable_documents=len(editable),all_payload_hashes_captured=True,external_support=receipt['archive_reference'])
raw=json.dumps(manifest,ensure_ascii=False,indent=2).encode('utf8');M=T/'tl-document-relocation-snapshot-20261206.json'
with M.open('xb')as f:f.write(raw);f.flush();os.fsync(f.fileno())
journal=T/'tl-document-relocation-journal-20261206.jsonl'
with journal.open('x',encoding='utf8')as f:
 def emit(x):f.write(json.dumps(x,ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
 for p in list(S.iterdir()):
  q=D/p.name;assert p.parent==S and q.parent==D and not q.exists()and p.resolve(strict=True)==p
  emit(dict(event='rename_intent',source=str(p),target=str(q)));p.rename(q);emit(dict(event='renamed',source=str(p),target=str(q)))
 assert not list(S.iterdir());S.rmdir()
 emit(dict(event='source_root_removed_empty'))
seen={p.relative_to(D).as_posix()for b,ds,fs in os.walk(D)for p in(Path(b)/n for n in fs)};assert seen=={r['path']for r in rows}
for i,r in enumerate(rows):
 assert sha(D/r['path'])==(r['sha256'],r['bytes']),r['path']
 if i%5000==0:print('Verified relocated',i,'files',flush=True)
for r in editable:assert sha(D/r['path'])==(r['sha256'],r['bytes']),r['path']
final={
 'Classic':('2026-12-05-revision7-final-r1/docx/TimeLearnerClassicAlgorithms.ru.docx','79ee49ac77b47e32759723cdf265b7e593410f96978beec040a2a870bad8a6a4',5706763),
 'Branch':('2026-12-05-revision7-final-r1/docx/TimeLearnerBranchAlgorithms.ru.docx','9d0f4ce60c50d769b23dec835fea13cd00113d899f2c70a6d33de6bfa1ec6694',4518060)}
for k,(name,h,size)in final.items():assert sha(D/name)==(h,size),k
N=D/'_Maintenance/2026-12-06-storage-cleanup';shutil.copyfile(M,N/'relocation-preserved-files.json');shutil.copyfile(journal,N/'relocation-journal.jsonl')
result=dict(kind='TimeLearner_documents_relocated_and_verified',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),old_root=str(S),new_root=str(D),files=len(rows),logical_bytes=sum(r['bytes']for r in rows),editable_documents_verified_unchanged=len(editable),all_file_hashes_verified=True,old_root_absent=not S.exists(),source_and_target_same_volume=True,final_reports={k:dict(path=str(D/name),sha256=h,bytes=size)for k,(name,h,size)in final.items()},external_support_archive=receipt['archive_reference'])
(N/'relocation-result.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8');(T/'tl-documents-relocation-result-20261206.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),'utf8');print(json.dumps(result),flush=True)
