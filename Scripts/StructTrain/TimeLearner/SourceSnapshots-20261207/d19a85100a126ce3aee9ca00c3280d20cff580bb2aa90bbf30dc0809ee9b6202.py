from pathlib import Path
import os,ast
p=Path(os.environ['TEMP']).resolve()/'tl-dispatch-core12-primary-archive-20261203.py';s=p.read_text('utf-8-sig');s=s.replace("D=T/(job+'-controls');assert not D.exists();D.mkdir()","D=T/(job+'-controls-r2');assert not D.exists();D.mkdir()")
old="data=(R/source).read_bytes();assert data==subprocess.check_output(['git','-C',str(R),'show',origin+':'+source]);ast.parse(data);(D/target).write_bytes(data)"
new="physical=(R/source).read_bytes();data=subprocess.check_output(['git','-C',str(R),'show',origin+':'+source]);assert physical.replace(bytes([13,10]),bytes([10]))==data.replace(bytes([13,10]),bytes([10]));ast.parse(data);(D/target).write_bytes(data)"
assert s.count(old)==1;s=s.replace(old,new);ast.parse(s);p.write_text(s,'utf8')
