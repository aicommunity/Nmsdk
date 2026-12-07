from pathlib import Path
import os,re,hashlib,json,shutil,datetime
D=Path('E:/Science-Repo/TimeLearner-Documents').resolve(strict=True);T=Path(os.environ['TEMP']);O=D/'_Maintenance/2026-12-06-storage-cleanup';assert O.is_dir()
def sha(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(1024**2),b''):h.update(b)
 return h.hexdigest()
editable=[]
for base,dirs,files in os.walk(D,followlinks=False):
 for name in files:
  p=Path(base)/name
  if p.suffix.lower()in('.docx','.docm','.odt'):editable.append(dict(path=p.relative_to(D).as_posix(),bytes=p.stat().st_size,sha256=sha(p)))
(O/'editable-documents-preserved.json').write_text(json.dumps(editable,ensure_ascii=False,indent=2),'utf8')
targets=[]
for base,dirs,files in os.walk(D,topdown=True,followlinks=False):
 p=Path(base)
 if p==D or'_Maintenance'in p.parts:continue
 eligible=bool(re.fullmatch(r'render-(?:classic|branch)(?:-[A-Za-z0-9]+)*',p.name))or p.name.startswith('lo-profile-')or p.name.startswith('visual-QA-pairs-r')
 if not eligible:continue
 assert p.is_relative_to(D)and p.resolve(strict=True)==p and not p.is_symlink()and not p.is_junction()
 total=0;count=0;protected=False
 for b,ds,fs in os.walk(p,followlinks=False):
  for n in ds+fs:
   z=Path(b)/n
   if z.is_symlink()or z.is_junction()or z.name=='.git':protected=True
  for n in fs:
   z=Path(b)/n
   if z.suffix.lower()in('.docx','.docm','.odt'):protected=True
   total+=z.lstat().st_size;count+=1
 if protected:continue
 targets.append(dict(path=str(p),bytes=total,files=count));dirs[:]=[]
before=shutil.disk_usage(D).free
(O/'render-cache-retirement-plan.json').write_text(json.dumps(dict(targets=targets,kind='generated_LO_profiles_and_DOCX_page_renders_only',source_DOCX_never_targets=True),ensure_ascii=False,indent=2),'utf8')
with(O/'render-cache-retirement-journal.jsonl').open('x',encoding='utf8')as f:
 for r in targets:
  p=Path(r['path']);assert p.resolve(strict=True)==p and p.is_relative_to(D)
  f.write(json.dumps(dict(event='remove_generated_directory',**r),ensure_ascii=False)+'\n');f.flush();os.fsync(f.fileno())
  shutil.rmtree(p);assert not p.exists()
for r in editable:
 p=D/r['path'];assert p.is_file()and p.stat().st_size==r['bytes']and sha(p)==r['sha256'],r['path']
out=dict(kind='retired_generated_DOCX_render_and_LO_caches',UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),directories_removed=len(targets),files_removed=sum(r['files']for r in targets),logical_bytes_removed=sum(r['bytes']for r in targets),editable_documents_verified_unchanged=len(editable),disk_free_before=before,disk_free_after=shutil.disk_usage(D).free)
(O/'render-cache-retirement-result.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8');(T/'tl-cleanup-documents-render-deletion-result-20261206.json').write_text(json.dumps(out,ensure_ascii=False,indent=2),'utf8');print(json.dumps(out))
