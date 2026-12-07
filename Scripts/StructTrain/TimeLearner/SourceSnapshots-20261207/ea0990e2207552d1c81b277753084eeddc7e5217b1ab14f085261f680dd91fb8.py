from pathlib import Path
import hashlib,json
from PIL import Image,ImageDraw
B=Path('E:/Science-Repo/TimeLearner-Documents/2026-12-05-revision7-authoring-a2')
O=B/'visual-QA-pairs-r2';O.mkdir(exist_ok=True)
records=[]
for name in ['Classic','Branch']:
 R=B/('render-'+name.lower()+'-r2')
 for first in range(2, 74 if name == "Classic" else 68, 2):
  canvas=Image.new('RGB',(1600,1165),'#d0d0d0');draw=ImageDraw.Draw(canvas)
  for i,page in enumerate([first,first+1]):
   p=R/('page-'+str(page).zfill(2)+'.png');raw=p.read_bytes();im=Image.open(p).convert('RGB');im.thumbnail((798,1130),Image.Resampling.LANCZOS)
   canvas.paste(im,(i*800+(800-im.width)//2,30));draw.text((i*800+10,9),name+' page '+str(page)+' | '+hashlib.sha256(raw).hexdigest()[:16],fill='black')
   records.append(dict(topology=name,page=page,path=str(p),sha256=hashlib.sha256(raw).hexdigest()))
  canvas.save(O/(name+'-'+str(first)+'-'+str(first+1)+'.png'))
(O/'source-pages.json').write_text(json.dumps(records,indent=2)+'\n','utf8')
print(O)
