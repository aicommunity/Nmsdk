from pathlib import Path
import subprocess,os,json,uuid,hashlib,zipfile
from lxml import etree
from pypdf import PdfReader
T=Path(os.environ['TEMP']).resolve();D=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-05-revision7-authoring-a2');lo=Path('C:/Program Files/LibreOffice/program');pop=Path('C:/Users/Bakhshiev/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin');rows=[]
for topology in ['Classic','Branch']:
 name=topology.lower();source=D/('draft-'+name+'-r6b')/('TimeLearner'+topology+'Algorithms.ru.docx');out=D/('render-'+name+'-r6b');out.mkdir();profile=D/('lo-profile-'+name+'-r6b');profile.mkdir();pipe='tl_v7_'+uuid.uuid4().hex;stdout=(out/'LO-server.log').open('wb')
 server=subprocess.Popen([str(lo/'soffice.exe'),'-env:UserInstallation='+profile.as_uri(),'--headless','--norestore','--nodefault','--nofirststartwizard','--accept=pipe,name='+pipe+';urp;StarOffice.ServiceManager'],stdout=stdout,stderr=subprocess.STDOUT,creationflags=subprocess.CREATE_NO_WINDOW)
 target=out/source.name;pdf=target.with_suffix('.pdf')
 try:
  result=subprocess.run([str(lo/'python.exe'),'-I','-B',str(T/'tl-refresh-v7-fields-20261202.py'),pipe,str(source),str(target),str(pdf)],capture_output=True,timeout=100,creationflags=subprocess.CREATE_NO_WINDOW)
  (out/'field-refresh.stdout').write_bytes(result.stdout);(out/'field-refresh.stderr').write_bytes(result.stderr)
  if result.returncode:raise RuntimeError('LO refresh failed: '+result.stderr.decode('utf8','replace')[-1000:])
 finally:
  if server.poll()is None:server.terminate()
  try:server.wait(timeout=10)
  except subprocess.TimeoutExpired:server.kill();server.wait(timeout=10)
  stdout.close()
 pages=PdfReader(str(pdf)).pages;subprocess.run([str(pop/'pdftoppm.exe'),'-r','120','-png',str(pdf),str(out/'page')],capture_output=True,check=True,timeout=100,creationflags=subprocess.CREATE_NO_WINDOW)
 with zipfile.ZipFile(target)as z:tree=etree.fromstring(z.read('word/document.xml'))
 ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math'}
 def card(p):raw=p.read_bytes();return dict(path=str(p),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
 text='\n'.join(p.extract_text()or''for p in pages);(out/'extracted-text.txt').write_text(text,'utf8')
 row=dict(topology=topology,source_build=card(source.parent/'build-manifest.json'),source_DOCX=card(source),render_copy_DOCX=card(target),PDF=card(pdf),pages=len(pages),rendered_PNGs=len(list(out.glob('page-*.png'))),OMML_expressions=len(tree.findall('.//m:oMath',ns)),inline_figures=len(tree.findall('.//w:drawing',ns)),all_pages_visually_reviewed=False,released=False)
 with zipfile.ZipFile(source)as z:source_tree=etree.fromstring(z.read('word/document.xml'))
 expected_math=len(source_tree.findall('.//m:oMath',ns));assert row['pages']==row['rendered_PNGs']and row['OMML_expressions']==expected_math and expected_math>=13
 (out/'render-manifest.json').write_text(json.dumps(row,ensure_ascii=False,indent=2),'utf8');rows.append(row);print(json.dumps({k:row[k]for k in ['topology','pages','inline_figures','OMML_expressions','released']}),flush=True)
(T/'tl-v7-new-r6b-render-20261205.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
