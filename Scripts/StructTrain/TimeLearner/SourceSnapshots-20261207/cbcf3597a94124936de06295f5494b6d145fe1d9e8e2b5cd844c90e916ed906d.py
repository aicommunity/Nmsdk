from pathlib import Path
import json,re,hashlib,os
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
V=R/'Docs/StructTrain/TimeLearner/AlgorithmDescriptions/revision7'
p=V/'BranchPlates.ru.md';raw=p.read_bytes();old=raw.decode('utf8');lines=old.splitlines(keepends=True);changes=[]
for i,line in enumerate(lines):
    if not line.startswith('## '):continue
    new=re.sub(r'(?<=\d)\.(?=\d)',',',line)
    if new!=line:
        assert re.findall(r'\d+(?:[.,]\d+)?',line)==[s.replace(',','.')for s in re.findall(r'\d+(?:[.,]\d+)?',new)]
        changes.append(dict(line=i+1,before=line.strip(),after=new.strip(),numeric_values_identical=True));lines[i]=new
assert len(changes)==6
p.write_bytes(''.join(lines).encode('utf8'))
qpath=V/'recipe-Branch.json';q=json.loads(qpath.read_bytes())
norm=p.read_bytes().replace(b'\r\n',b'\n')
for c in q['chapters']:
    if c['file']['path']==p.relative_to(R).as_posix():c['file'].update(bytes=len(norm),sha256=hashlib.sha256(norm).hexdigest())
qpath.write_bytes((json.dumps(q,ensure_ascii=False,indent=2)+'\n').encode())
proof=dict(kind='timelearner_v7_Russian_decimal_heading_correction',schema_version=1,changes=changes,all_numeric_values_identical=True,primary_data_and_figures_unchanged=True,previous_generation='r5c',new_Branch_generation='r5d',released=False)
out=V/'DecimalHeadingCorrection-20261205.json';assert not out.exists();out.write_bytes((json.dumps(proof,ensure_ascii=False,indent=2)+'\n').encode())
T=Path(os.environ['TEMP']).resolve();old_renderer=(T/'tl_render_v7_bibliography_r5c_20261205.py').read_text('utf8')
new_renderer=old_renderer.replace("for topology in ['Classic','Branch']:","for topology in ['Branch']:").replace('r5c','r5d')
out=T/'tl_render_v7_bibliography_r5d_20261205.py';assert not out.exists();out.write_text(new_renderer,'utf8')
print('Six Branch prose headings corrected; all numerical values unchanged.')
