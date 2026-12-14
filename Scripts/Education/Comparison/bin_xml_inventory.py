"""Verify the archival XML delta against Bin 97f3397a5d. Never launch legacy projects."""
from pathlib import Path
import csv, subprocess, re, sys, hashlib
from lxml import etree as xml

baseline='97f3397a5d0472a3754bddf779d8a996cb436a4a'
def git(*args):
    return subprocess.check_output(['git','-C','Bin',*args])
def parse(data):
    return xml.fromstring(data,xml.XMLParser(encoding='windows-1251',resolve_entities=False))
def correction(path,data):
    if path.startswith('Configs/!OldConfigs/OldExperiments/'):
        for name,value in [('ComPort',7),('ServoNumber',1)]:
            pattern=rb'(<%s Type="unsigned char" PType="257">)%c(</%s>)'%(name.encode(),value,name.encode())
            data,n=re.subn(pattern,lambda m:m[1]+str(value).encode()+m[2],data)
            assert n==1
        return 'decimal-byte',data
    assert path in ['Configs/!OldConfigs/OnlineTest/CvTest/'+x+'.xml' for x in ('CvTest','Parameters')]
    for cls in [b'TCaptureImageSequence',b'Reduce']:
        data,n=re.subn(rb'Class='+cls+rb'(?=[ >])',b'Class="'+cls+b'"',data)
        assert n==1
    return 'quote-class',data

def main(apply=False):
    if apply:
        assert git('rev-parse','HEAD').decode().strip()==baseline
        assert git('branch','--show-current').strip()==b'work/nm-education' and not git('status','--porcelain')
    paths=git('ls-tree','-r','--name-only','-z',baseline,'Configs').decode().split('\0')
    rows=[]
    changes=[]
    for path in sorted(p for p in paths if p.endswith('.xml')):
        f=Path('Bin')/path
        data=f.read_bytes()
        action='valid'
        if path.startswith('Configs/!OldConfigs/') and f.name!='Interface.xml' and (b'\x07' in data or b'Class=TCaptureImageSequence' in data or f.parent.name=='CvTest' or b'<ComPort Type="unsigned char"' in data):
            old=git('show',baseline+':'+path).replace(b'\r\n',b'\n')
            try:parse(old)
            except xml.XMLSyntaxError:
                action,fixed=correction(path,old)
                parse(fixed)
                if apply:
                    assert data.replace(b'\r\n',b'\n')==old
                    _,out=correction(path,data)
                    changes.append((f,out))
                    data=out
                assert data.replace(b'\r\n',b'\n')==fixed
        try:t=parse(data)
        except xml.XMLSyntaxError:
            assert f.name=='Interface.xml'
            parse(re.sub(rb'<(/?)(\d+)(?=[\s/>])',rb'<\1Legacy\2',data))
            action='numeric-element-name-unchanged'
            t=None
        overlay=t is not None and t.tag=='SaveProperties'
        gaps=[x.tag for x in t.iter() if x.get('Class') and x.find('Components') is None] if overlay else []
        rows.append([path,action,int(overlay),' '.join(gaps),hashlib.sha256(data.replace(b'\r\n',b'\n')).hexdigest()])
    assert sum(x[1]=='decimal-byte' for x in rows)==9 and sum(x[1]=='quote-class' for x in rows)==2
    for f,data in changes:f.write_bytes(data)
    with Path('Docs/Audit/Branch-History/Bin-XML.csv').open('w',encoding='utf-8-sig',newline='') as f:
        csv.writer(f,lineterminator="\n").writerows([['path','decision','save_properties','without_components','sha256_lf'],*rows])

if __name__=='__main__':main(sys.argv[1:]==['--apply'])
