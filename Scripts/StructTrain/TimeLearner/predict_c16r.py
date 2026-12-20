"""Prediction from the D325 / A266 controls, before native training."""
from .packet_family_study import require, read, sealed, sha


def prediction(root):
    parent=root.parent/'C16'
    require(sha(parent/'manifest.json')=='1d67a2342c12f2d9db091bd86bd9a3d3d7739b9d9ce92dc9dfec0b8d9595ebd1',
            'changed predecessor')
    c,d,h=sealed(root)
    require(c==read(parent/'sealed/commitment.json') and
            c['design']=='c6e49233ffe772d9b43064bc64287477a2e0fe02399bc18c56025d76f90deb95',
            'C16R must reuse C16')
    folder=root/'controls'
    rows=[list(map(int,l.split())) for l in (folder/'panel.txt').read_text().splitlines()]
    require(rows==[list(s.ticks) for s in d.calibration],'training or calibration mismatch')
    result={}
    for m,key in [('D-gap',5),('A-sync',0)]:
        lines=(folder/(m[0]+'.txt')).read_text().splitlines()
        values={b:x for a,b,*x in map(str.split,lines) if int(a)==key}
        x=values['settings']
        ref=dict(training=' '.join(values['training'][:3]),accepted=values['calibration'][-1])
        if m=='D-gap':
            ref.update(settings=' '.join(['1',*x[1:3],'0',*x[3:]]),step=key,offset=int(x[0]))
            require(values['guard'][2:]==values['training'][0:1]+values['training'][2:3],
                    'extra constraint limits training')
        else:
            ref.update(settings=' '.join(['0',*x]+['86000000']*4))
        require(float(ref['accepted'])>0,'unseparated prediction')
        result[m]=ref
    return result
