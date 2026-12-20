"""Audit only C16R and S25-N training/calibration and a repeat of the target."""
from .packet_family_study import require, observation, properties, sha, read
import json

def panel(folder,m):
    x=read(folder/m/(m+'-train.json'))
    t=read(folder/m/'training.json')
    r=json.loads(t['model'])
    q=r['request']
    require(not x['inputs'] and x['train'] and len(x['calibration'])==16,'unexpected panel')
    rows=[x['target'],*x['calibration']]
    if m=='D-gap':
        rows.append([q['site'],q['length'],q.get('middle_contacts',2),q['resistance'],
                     q['shared_resistance'],q['middle_scale'],q['distal_scale'],r['threshold']])
    else:
        require(t['evidence']['edits']==1 and q['gain']==2.1598832842500046 and q['turn_on']==.019279869369902336,'changed stem')
    return ''.join(' '.join(map(str,row))+'\n' for row in rows)


def controls(folder,base):
    def source(name,path,method):
        root=base/name
        digest={'C16R':'1fb9cafad863b6ade5594bdb8d53d0988b7d30ef42d1301dc9d26139c013c7b6',
                'S25':'7db92b18ec09c49630e67515aedbfa5542741e5186e73aed9519d4b873d83cc1'}[name]
        require(sha(root/'manifest.json')==digest,'parent index')
        index=read(root/'manifest.json')
        loc=root/path/method
        files=[loc/'training.json',loc/(method+'-train.json')]
        if method=='D-gap':
            for stage in ('train','cold'):
                p=loc/(method+'-'+stage)
                files.extend([p.with_suffix('.json'),p/'Parameters_00.xml',p/'usage.json',p/'initial.json'])
        for f in files:
            require(sha(f)==index[str(f.relative_to(root))],'source file')
        require(panel(loc.parent,method)==(folder/(method[0]+'.in')).read_text(),'control stimuli')
        return loc
    d=source('C16R','','D-gap')
    a=source('S25','S25-N','A-S')
    def data(m):
        return {(int(i),tag):list(map(float,x)) for i,tag,*x in
                map(str.split,(folder/(m+'.txt')).read_text().splitlines())}
    ax=data('A')
    old=json.loads(read(a/'training.json')['model'])
    require(ax[1,'links']==old['request']['unit_links'] and
            abs(ax[1,'calibration'][2]-old['threshold'])<1e-12,'original edit')
    tr,m,_,_=observation(d/'D-gap-train',d/'D-gap-train.json')
    cold,loaded,_,_=observation(d/'D-gap-cold',d/'D-gap-cold.json')
    require(loaded==m and properties(d/'D-gap-train')['PacketModel']==
            properties(d/'D-gap-cold')['PacketModel'],'cold XML')
    trace,=cold
    require(tr[17].output==tr[34].output==trace.output,'spikes')
    repeated=max(abs(x-y) for t in (tr[17],tr[34]) for x,y in zip(t.potential,trace.potential))
    t=data('D')
    delta=max(abs(t[0,'training'][1]-m['late_max']),abs(t[0,'calibration'][0]-m['foil_max']))
    require(m['threshold']==t[0,'calibration'][2]==t[1,'calibration'][2],'threshold')
    return dict(D326=dict(original=min(t[0,'calibration'][-2:]),rounded=min(t[1,'calibration'][-2:]),
                          xml_equal=True,max_peak_discrepancy=delta,repeat_max=repeated,
                          peak_shift=t[1,'training'][1]-t[0,'training'][1]),
                A267=dict(before=ax[0,'calibration'][1],after=ax[1,'calibration'][1],
                          original=ax[0,'links'],corrected=ax[1,'links']))
