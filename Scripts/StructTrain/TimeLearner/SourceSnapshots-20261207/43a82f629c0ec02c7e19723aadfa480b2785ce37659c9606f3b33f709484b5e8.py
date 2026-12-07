from pathlib import Path
from PIL import Image,ImageDraw
B=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-05-revision7-authoring-a2');Q=B/'visual-QA-pairs-r4a';Q.mkdir(exist_ok=True)
pairs={'Classic':[(23,24),(37,38),*[(n,n+1)for n in range(44,72,2)],(72,)],'Branch':[(35,36),(37,38),(66,67)]}
for name,groups in pairs.items():
 for pages in groups:
  path=Q/(name+'-'+'-'.join(str(n).zfill(2)for n in pages)+'.png')
  if path.exists():continue
  imgs=[]
  for n in pages:
   im=Image.open(B/('render-'+name.lower()+'-r4a')/('page-'+str(n).zfill(2)+'.png')).convert('RGB');im.thumbnail((798,1130));imgs.append(im)
  out=Image.new('RGB',(800*len(imgs),1165),'#cccccc');d=ImageDraw.Draw(out)
  for i,(n,im)in enumerate(zip(pages,imgs)):d.text((800*i+8,8),name+' page '+str(n),fill='black');out.paste(im,(800*i,30))
  out.save(path)
print('20 readable current-generation page groups generated; this is not visual acceptance.')
