"""Separate dynamic checks, not members of the 117 measurement jobs."""
from run_matrix import run, work
from metrics import graphs, identical, shape, physical, rows
import json, sys

label=sys.argv[1]
base=work/label
tests={}
def test(name, fn):
    try:
        tests[name]=fn()
    except Exception as e:
        tests[name]=dict(error=str(e))
    print(name,tests[name],flush=True)

def lifecycle(kind):
    run(label,'22','B',kind,test=kind)
    g=graphs(base/f'22-B-{kind}')
    result={str(k):shape(v) for k,v in g.items()}
    for phase in [3,4]:
        if phase in g: result[f'equal{phase}']=identical(g[phase],g[0])
    if kind=='toggle':
        cold=graphs(base/'22-A-1')[0]
        result['unit']=identical(g[3],cold)
    return result

def edge(name,changes):
    r=run(label,'22','B',name,patch=changes)
    p=base/f'22-B-{name}'
    g=graphs(p)
    rec=rows(p/'recommend.csv')
    return dict(shape=shape(g[0]),recommended=[x[7] for x in rec],unchanged=identical(g[0],g[2]),
                firstRC=g[0][0][5:7],flags=[int(x[15]) for x in rec])

def reload(mode):
    p=base/f'22-{mode}-1-stock'
    q=base/f'22-{mode}-reload'
    run(label,'22',mode,'reload',source=p)
    original=graphs(base/f'22-{mode}-1')[1]
    new=graphs(q)[0]
    return dict(equal=identical(original,new),physical=identical(physical(original),physical(new)),
                before=shape(original),after=shape(new))

def absent():
    a=run(label,'22','A','legacy',patch={'UseAutoPreset':None})
    p=base/'22-A-legacy'
    return dict(equal=identical(graphs(p)[1],graphs(base/'22-A-1')[1]),
                iterations=len(rows(p/'iterations.csv')),stop=a['events'][1])

for t in ('reset','toggle','resize','pattern'):
    test(t,lambda:lifecycle(t))
for name,changes in [('equal',{'InputPattern':'0.2\n'*4+'0.2'}),
                     ('short',{'InputPattern':'0.1995\n0.1\n0.1\n0.1\n0.2'}),
                     ('width',{'InputPattern':'0\n0\n0\n0\n0.001'}),
                     ('cap',{'MaxDendriteLength':3})]:
    test(name,lambda:edge(name,changes))
for mode in 'ABC':
    test('reload'+mode,lambda:reload(mode))
test('legacy',absent)
(base/'checks.json').write_text(json.dumps(tests,indent=2))
