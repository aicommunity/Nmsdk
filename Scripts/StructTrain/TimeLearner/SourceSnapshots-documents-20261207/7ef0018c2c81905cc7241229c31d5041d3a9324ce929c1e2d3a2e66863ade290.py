from pathlib import Path
import re,json,hashlib
from lxml import etree
ROOT=Path(__file__).resolve().parents[1]
old=Path('E:/Science-Repo/TimeLearner-Documents/2026-11-19-revision4-review/figures-all-a2')
records=[]
for topology,title in [('classic','Независимые пути при M = 2'),('branch','Общая ветвь при M = 2')]:
    for index,response in [(0,'TP'),(1,'TN')]:
        source=old/(topology+'-n2-'+str(index)+'.svg')
        source_png=source.with_suffix('.png')
        target=ROOT/'figures'/(topology+'-n1-native-n2-'+response+'.svg')
        old_png=target.with_suffix('.png')
        digest=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
        if digest(source_png)!=digest(old_png):raise ValueError('PNG source identity mismatch')
        svg=source.read_text(encoding='utf-8')
        match=re.search(r'<text ([^>]*)transform="translate\([^ ]+ ([^)]+)\)"([^>]*)>Двухвходовая[^<]*</text>',svg)
        if not match:raise ValueError('Expected single text title')
        element='<text '+match.group(1)+'x="228.6" y="'+match.group(2)+'" text-anchor="middle"'+match.group(3)+'>'+title+'</text>'
        changed=svg[:match.start()]+element+svg[match.end():]
        ns={'s':'http://www.w3.org/2000/svg'}
        getpaths=lambda text:etree.fromstring(text.encode()).xpath('//s:path/@d',namespaces=ns)
        if getpaths(svg)!=getpaths(changed):raise ValueError('Plot paths changed')
        target.write_text(changed,encoding='utf-8')
        (ROOT/'figures'/(old_png.stem+'.original.png')).write_bytes(old_png.read_bytes())
        records.append(dict(svg=str(target),png=str(old_png),source_svg=str(source),source_svg_sha256=digest(source),source_png_sha256=digest(source_png),modified_svg_sha256=digest(target),change='title text only',all_SVG_paths_unchanged=True))
(ROOT/'sources'/'plot-title-clarifications.json').write_text(json.dumps(records,ensure_ascii=False,indent=2),encoding='utf-8')
print(len(records))
