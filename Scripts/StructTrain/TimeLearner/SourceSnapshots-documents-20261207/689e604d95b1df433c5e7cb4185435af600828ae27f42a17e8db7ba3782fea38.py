from pathlib import Path
import collections,hashlib,json,zipfile
from lxml import etree as E
p=Path(r'E:/Science-Repo/TimeLearner-Documents/2026-11-26-v5-user-comments-review');source=p/'TimeLearnerClassicAlgorithms.commented-source.ru.docx';raw=source.read_bytes();ns={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main','m':'http://schemas.openxmlformats.org/officeDocument/2006/math','r':'http://schemas.openxmlformats.org/package/2006/relationships'};w='{'+ns['w']+'}';m='{'+ns['m']+'}'
def text(n):return ''.join((e.text or '')if e.tag in [w+'t',w+'delText',m+'t']else'\n'if e.tag in [w+'br',w+'cr']else'\t'if e.tag==w+'tab'else''for e in n.iter())
ex=json.loads((p/'comments-extracted.json').read_bytes());comments={c['id']:dict(c,contexts=[],anchored_text=[],anchor_counts=dict(start=0,end=0,reference=0))for c in ex['comments']};parts={};rels=[]
with zipfile.ZipFile(source)as z:
 styles=E.fromstring(z.read('word/styles.xml'));levels={}
 for style in styles:
  level=style.find('./'+w+'pPr/'+w+'outlineLvl')
  if level is not None:levels[style.get(w+'styleId')]=int(level.get(w+'val'))+1
 modern=E.fromstring(z.read('word/commentsExtended.xml'));modern_rows=[{E.QName(k).localname:v for k,v in e.attrib.items()}for e in modern];assert len(modern_rows)==33 and all(e.get('done')=='0'and'paraIdParent'not in e for e in modern_rows)
 for part in z.namelist():
  if not part.startswith('word/')or not part.endswith('.xml')or'/comments'in part:continue
  root=E.fromstring(z.read(part));paragraphs=root.xpath('.//w:p',namespaces=ns)
  if not paragraphs:continue
  rows=[];heads=[];active=set();buffers=collections.defaultdict(list)
  for index,para in enumerate(paragraphs):
   style=para.find('./'+w+'pPr/'+w+'pStyle');style=style.get(w+'val')if style is not None else None;plain=text(para);level=None
   if style in levels:level=levels[style]
   if level is not None:heads=heads[:level-1]+[plain]
   anchors=[]
   for e in para.iter():
    if e.tag in [w+'commentRangeStart',w+'commentRangeEnd',w+'commentReference']:
     cid=e.get(w+'id');kind={w+'commentRangeStart':'start',w+'commentRangeEnd':'end',w+'commentReference':'reference'}[e.tag];assert cid in comments,(part,cid);comments[cid]['anchor_counts'][kind]+=1;anchors.append(dict(id=cid,kind=kind))
     if kind=='start':active.add(cid)
     elif kind=='end':active.discard(cid)
    elif e.tag in [w+'t',w+'delText',m+'t']:
     for cid in active:buffers[cid].append(e.text or'')
   for cid in active:buffers[cid].append('\n')
   rows.append(dict(index=index,style=style,headings=list(heads),text=plain,anchors=anchors))
  for row in rows:
   for cid in {a['id']for a in row['anchors']}:comments[cid]['contexts'].append(dict(part=part,paragraph_index=row['index'],headings=row['headings'],paragraph=row['text'],preceding=[r['text']for r in rows[max(0,row['index']-2):row['index']]],following=[r['text']for r in rows[row['index']+1:row['index']+3]]))
  for cid,buf in buffers.items():comments[cid]['anchored_text'].append(dict(part=part,text=''.join(buf)))
  parts[part]=rows
 relroot=E.fromstring(z.read('word/_rels/document.xml.rels'));rels=[dict(e.attrib)for e in relroot if'comments'in e.get('Type','')];types=E.fromstring(z.read('[Content_Types].xml'));overrides=[dict(e.attrib)for e in types if'comments'in e.get('PartName','')];comment_parts=[n for n in z.namelist()if'comments'in n.lower()]
 for c in comments.values():assert c['anchor_counts']==dict(start=1,end=1,reference=1),(c['id'],c['anchor_counts'])
 assert len(comments)==len(E.fromstring(z.read('word/comments.xml')).findall(w+'comment'))==33
 result=dict(kind='timelearner_user_v5_comment_context_review',schema_version=1,source=dict(path=str(source),sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw)),comment_count=33,all33_comment_ranges_and_references_verified=True,relationships=rels,content_types=overrides,comment_parts=comment_parts,modern_thread_records=modern_rows,all33_unresolved_and_no_nested_replies=True,comments=list(comments.values()))
 (p/'comments-with-context.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8');(p/'document-body.txt').write_text('\n\n'.join(str(r['index'])+' ['+str(r['style'])+'] '+r['text']for r in parts['word/document.xml']),encoding='utf-8');assert hashlib.sha256(source.read_bytes()).hexdigest()==result['source']['sha256'];print(json.dumps(dict(comments=33,body_paragraphs=len(parts['word/document.xml']),all_anchors_verified=True,comment_parts=comment_parts)))
