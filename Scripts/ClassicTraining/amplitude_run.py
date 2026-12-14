"""Sequential checks on disposable copies of Prepared/trainer and learner.
Arguments: diagnostic exe, Prepared directory, ordered Iris delays, output, cases.
"""
from pathlib import Path
import csv,sys,subprocess,shutil,re,xml.etree.ElementTree as ET
exe,base,inp,out=map(lambda x:Path(x).resolve(),sys.argv[1:5])
with inp.open(encoding='utf-8-sig') as data:
    patterns={int(row[0]):row[2:] for row in list(csv.reader(data))[1:]}
assert all(len(p)==5 for p in patterns.values())
for key in sys.argv[5:]:
    learner=key=='learner'
    mode,index,limit=(0,22,0) if learner else map(int,key.split('-'))
    dest=out/key
    shutil.copytree(base/('learner' if learner else 'trainer'),dest)
    if not learner:
        for xml in ['Model_00.xml','Parameters_00.xml']:
            path=dest/xml
            s=path.read_text(encoding='utf8')
            s,n=re.subn(r'(<InputPattern [^>]+>).*?(</InputPattern>)',lambda m:m[1]+'\n'.join(patterns[index])+m[2],s,flags=re.S)
            assert n==1
            for prop,val in [('AmplitudeNormalizationMode',mode),('MaxNormalizationSynapses',limit)]:
                s=s.replace('<CalculateMode ',f'<{prop} Type="int" PType="257" IoType="17">{val}</{prop}>\n<CalculateMode ')
            path.write_text(s,encoding='utf8')
    with (dest/'patterns.txt').open('w') as stream:
        for mask in range(5):
            p=patterns[index].copy()
            if mask:p[mask-1]='1.0'
            print(-mask,*p,file=stream)
        for k in range(1,151,5):
            print(k,*patterns[k],file=stream)
    with (dest/'console.log').open('wb') as log:
        subprocess.run([exe,'-c',dest/'project.ini','-s','-t','36' if learner else '62','-x','-S'],
                       check=True,cwd=dest,stdout=log,stderr=subprocess.STDOUT)
    tree=ET.parse(dest/'Model_00.xml')
    print(key,tree.findtext('.//IsNeedToTrain'),tree.findtext('.//NumDendriteMembranePartsVec'),flush=True)
    assert tree.findtext('.//IsNeedToTrain')=='0'
    if not learner:
        assert tree.findtext('.//AmplitudeNormalizationMode')==str(mode)
        assert len((dest/'response.csv').read_text().splitlines())==35
