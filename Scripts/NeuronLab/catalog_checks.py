"""Publish the eight catalogue layouts after a successful QtTest run."""
from pathlib import Path
import json
import shutil
import sys
from PIL import Image

out=Path(__file__).resolve().parents[2]/'Docs/GUI/NeuronLab'
source=Path(sys.argv[1])
summaries=[]
for job in range(8):
    folder=source/str(job)
    lines=(folder/'tests.log').read_text(encoding="utf-8").splitlines()
    assert lines[-1]=='DONE' and not any(l.startswith(('CLIP ','FAIL ','ERROR ')) for l in lines)
    assert all('OK '+label in lines for label in ('specific paper link','fixed number','empty','favourite','removed','keyboard','window bounds','paper search'))
    assert sum(l.startswith('OK render ') for l in lines)==68
    assert sum(l.startswith('OK lesson ') for l in lines)==18
    assert sum(l.startswith('OK citation ') for l in lines)==6
    pictures={}
    for name in ('home','configs','markdown','paper','topics'):
        path=folder/(name+'.png')
        with Image.open(path) as im:
            pictures[name]=im.size
            im.verify()
    summaries.append(dict(window=lines[-2],images=pictures,checks=lines[:-2]))
for job,name,stem in ((0,'home','ru-home'),(6,'home','dark-home'),(0,'configs','configurations'),
                      (0,'markdown','configuration-details'),(1,'paper','publication'),(5,'home','catalog-small'),
                      (6,'topics','topics')):
    shutil.copyfile(source/str(job)/(name+'.png'),out/'Screenshots'/(stem+'.png'))
(out/'CatalogChecks.json').write_text(json.dumps(summaries,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print([s['window'] for s in summaries])
