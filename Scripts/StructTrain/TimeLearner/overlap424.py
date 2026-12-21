"""Descriptive coverage on known tasks, separate from first-attempt outcomes."""
import json,sys
from pathlib import Path
from .packet_family_study import require,read


def study(base):
    old=read(base/'D419/summary.json')
    known=read(base/'D423/summary.json')
    fixed=read(base/'D421/forecast.json')
    variants=read(base/'D424/forecast.json')
    require(set(old)==set(fixed) and set(known)==set(variants)==set(old)|{'C30'},'data')
    tasks=['S25-N']+['C'+str(i) for i in range(16,31)]
    require(set(tasks)==set(known),'tasks')
    rows={}
    for k in tasks:
        ax=known[k]['all']
        if k!='C30':
            staged=old[k]['staged']['threshold'] is not None
            previous='accepted' in fixed[k]
            basic=old[k]['D-S']['status']=='ok'
            require(old[k]['target']==known[k]['target'] and
                    (old[k]['coupled']['status']=='ok')==(ax['status']=='ok'),'prior results')
        else:
            def ok(m):
                a=read(base/k/m/'training.json')
                require(a['error'] or a['windows']==51,'calibration')
                return not a['error']
            staged=ok('D-staged')
            previous=ok('D-fixed')
            basic=ok('D-S')
            require(ok('A-coupled')==(ax['status']=='ok'),'axon')
        q=variants[k]
        signed='accepted' in q
        if 'D' in known[k]:
            require(not previous and signed==(known[k]['D']['status']=='ok'),'signed placement')
        else:
            require(previous==signed,'unchanged choice')
        rows[k]=dict(initial=basic,fixed=previous,displaced=signed,staged=staged,
                     coupled=ax['status']=='ok',conditional=k=='C28')
    cases=[k for k in tasks if not rows[k]['conditional']]
    def pair(a,b):
        return {name:[k for k in cases if (rows[k][a],rows[k][b])==bits] for name,bits in
               [('left',(True,False)),('right',(False,True)),('both',(True,True)),('neither',(False,False))]}
    return dict(cases=rows,studied=len(cases),counts={m:sum(rows[k][m] for k in cases)
               for m in ['initial','fixed','displaced','staged','coupled']},
               displaced_vs_staged=pair('displaced','staged'),displaced_vs_coupled=pair('displaced','coupled'))


if __name__=='__main__':
    print(json.dumps(study(Path(sys.argv[1])),indent=2,sort_keys=True))
