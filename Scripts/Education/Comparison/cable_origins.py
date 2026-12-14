"""Audit cable input headings and track active channels through the isolated Bin history."""
from pathlib import Path
import csv
import subprocess as sp
from lxml import etree as et
def git(*args):
 return sp.check_output(['git','-C','.lab/history/Nmsdk-Bin.git','--no-lazy-fetch',*args])

base=Path('Docs/Audit/Branch-History')
projects=('CableNeuronMulti_Lengths','CableNeuronParametersTest')


def verify():
    with (base/'Cable-Inputs.csv').open(encoding='utf-8-sig') as f:
        rows=list(csv.DictReader(f))
    assert len(rows)==40
    for r in rows:
        path='/Components/'.join(r['node'].split('.'))+'/Parameters'
        for file in ('Model_00.xml','Parameters_00.xml'):
            p=et.parse(str((Path('Bin')/r['project']).with_name(file))).find(path)
            for column,field in [('length','ModelMaxLength'),('independent',r['field']),
                                 ('mode','CalcMode'),('dx','dx'),('Rm','Rm'),('Ri','Ri'),('Cm','Cm')]:
                assert float(p.findtext(field))==float(r[column]),(file,r['node'],column)
        status='zero resistance' if float(r['independent'])==0 else (
            'length below spacing' if float(r['length'])<float(r['dx']) else 'valid')
        assert r['status']==status and (int(r['errors_final'])==0)==(status=='valid')


def history():
    paths=[':(glob)**/'+n+'/'+f+'_00.xml' for n in projects for f in ('Model','Parameters')]
    log=git('log','--all','--full-history','-m','--raw','--no-abbrev','--no-renames',
            '--format=%H','--',*paths).decode()
    for line in log.splitlines():
        if not line:continue
        if not line.startswith(':'):
            rev=line
            continue
        meta,path=line.split('\t')
        blob=meta.split()[3]
        if not int(blob,16):continue
        tree=et.fromstring(git('cat-file','blob',blob))
        for node in tree.findall('Model/Components/*'):
            if not node.tag.startswith('CableNeuron'):continue
            soma=node.find('Components/Soma1')
            channel=soma.find('Components/ExcChannel')
            a=[int(n.findtext('Parameters/Activity')) for n in [node,soma,channel]]
            p=channel.find('Parameters')
            length,dx=map(float,[p.findtext('ModelMaxLength'),p.findtext('dx')])
            mode=int(p.findtext('CalcMode'))
            value=float(p.findtext('D' if mode else 'CableMembraneResistance'))
            yield (rev,path,blob,node.tag,*a,mode,value,length,dx,length/dx if dx else '',
                   'zero dx' if not dx else 'zero' if not value else 'short' if length<dx else 'ok')


if __name__=='__main__':
    verify()
    rows=sorted(set(history()))
    inactive=[r for r in rows if projects[1] in r[1] and r[3] in
              ('CableNeuron2','CableNeuron4','CableNeuron5')]
    assert len(inactive)==60 and all(r[4:9]==(0,0,0,0,0.) for r in inactive)
    for rev,sizes in [('da6804cc49a',{4:.003,5:.002}),
                      ('5a28f8e3519',{4:.0004,5:.0008,8:.003,9:.002}),
                      ('0afa9b4f5d3',{4:.0004,5:.0008,8:.003,9:.002})]:
        for layer in ('Model_00.xml','Parameters_00.xml'):
            for index,length in sizes.items():
                entry,=[r for r in rows if r[0].startswith(rev) and projects[0] in r[1]
                        and r[1].endswith(layer) and r[3]=='CableNeuron'+str(index)]
                assert entry[4:7]==(1,1,1) and entry[9:11]==(length,.001)
    print(len(rows),len({x[0] for x in rows}),len({x[2] for x in rows}))
    print(set((x[3],*x[4:7],x[-1]) for x in rows if x[-1]!='ok'))
    with (base/'Cable-Origins.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow('commit path blob neuron active soma_active channel_active mode independent length dx ratio check'.split())
        writer.writerows(rows)
