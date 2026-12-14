"""Check each restored value and reject edits to unrelated lines in audited files."""
from pathlib import Path
import csv, subprocess
from collections import defaultdict, Counter
from lxml import etree as xml

def load(data):
    return xml.fromstring(data,parser=xml.XMLParser(encoding='windows-1251',resolve_entities=False,huge_tree=True)).getroottree()

def index(tree):
    return {tree.getpath(e):e for e in tree.iter() if e.get('Type') in ('d','double','float','f')}

changes=defaultdict(list)
review=Counter()
with open('Docs/Audit/Numeric-Parameters-Integrity.csv',encoding='utf-8-sig') as f:
    for row in csv.DictReader(f):
        if row['action']=='restore':changes[row['project']].append(row)
        else:review[row['xpath'].split('/')[-1]]+=1
verified=0
for name,rows in changes.items():
    orig=subprocess.check_output(['git','-C','Bin','show','b2b398787:'+name])
    result=Path('Bin',name).read_bytes()
    old=index(load(orig))
    new=index(load(result))
    expected=orig.splitlines()
    for r in rows:
        key=r['xpath']
        a,b=old[key],new[key]
        assert a.sourceline==b.sourceline and a.tag==b.tag
        assert float(a.text.replace(',','.'))==float(r['after'])
        assert float(b.text)==float(r['before'])
        assert a.getparent().getparent().get('Class')==b.getparent().getparent().get('Class')
        i=a.sourceline-1
        expected[i]=expected[i].replace(b'>'+a.text.encode()+b'<', b'>'+b.text.encode()+b'<')
        verified+=1
    assert result.splitlines()==expected,name
print(len(changes),'files;',verified,'values;',dict(review))
