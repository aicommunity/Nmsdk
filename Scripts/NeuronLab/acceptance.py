"""Bundle the acceptance evidence using source files in the local build tree."""
from worker import *
from PIL import Image
from xml.etree import ElementTree as ET
build=Path(sys.argv[1])
visual,smoke,copy,plans,selector=[build/f for f in sys.argv[2:7]]
target=root/'Docs/GUI/NeuronLab'
pictures=target/'Screenshots';pictures.mkdir(exist_ok=True)
def shrinklog(file):
    rows=file.read_text(encoding='utf8').splitlines()
    assert not any(line.startswith(('FAIL ','ERROR ','CLIP ')) for line in rows)
    return [t for t in rows if not t.startswith(('OK wait ','OK ticks ','OK 960 ticks ','OK visible '))]
case=[]
for i in range(8):
    folder=visual/str(i)
    lines=shrinklog(folder/'tests.log')
    assert sum(x.startswith('OK lesson ') for x in lines)==18
    files=list(folder.glob('*.png'))
    assert len(files)==8
    images={}
    for path in files:
        img=Image.open(path)
        assert img.width and img.height
        images[path.stem]=[img.width,img.height];img.verify()
    case.append(dict(test=i,window=lines[-1],images=images))
for base in (smoke,copy,plans):
    assert shrinklog(base/'0/tests.log')[-1]=='DONE'
export={}
for path in (smoke/'0').glob('Report-*'):
    if path.suffix=='.pdf':assert path.read_bytes().startswith(b'%PDF')
    if path.suffix in ('.xml','.svg'):ET.parse(path)
    if path.suffix=='.html':assert path.read_bytes().count(b'data:image/png;base64,')>=2
    if path.suffix=='.csv':assert len(csvrows(path))==960
    if path.suffix=='.png':Image.open(path).verify()
    export[path.suffix]=path.stat().st_size
assert len(export)==6
for where,prefix,names in [(visual/'0','ru',['home','article']), (visual/'6','dark',['home','N02Tree']),
    (visual/'7','en',['Fig5']), (visual/'4','small',['N02Six']), (visual/'5','font',['Fig5']),
    (smoke/'0','run',['changed','compare','family','matrix']), (selector/'third','scenario',['selector'])]:
    for name in names:shutil.copyfile(where/(name+'.png'),pictures/(prefix+'-'+name+'.png'))
tests={}
for sample in ('default','third','designer','roundtrip','cli'):
    evidence=shrinklog(selector/sample/'events.txt')
    assert 'PASS' in evidence
    tests[sample]=[x for x in evidence if len(x)<90 and ':' not in x]
bundle=dict(layout=case,smoke=shrinklog(smoke/'0/tests.log'),handoff=shrinklog(copy/'0/tests.log'),
            series=shrinklog(plans/'0/tests.log'),exports=export,scenarios=tests)
(target/'Acceptance.json').write_text(json.dumps(bundle,ensure_ascii=False,indent=2),encoding='utf8')
print([row['window'] for row in case],export)
