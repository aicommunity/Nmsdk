"""Offline HTML for inspecting each selected run without server or external libraries."""
from collect import out
from metrics import work, keys, json, rows, trace
from pathlib import Path
import sys

def build(labels):
    bundle={}
    for l in labels:
        allr=json.loads((out/l/'results.json').read_text())
        bundle[l]={}
        for key in keys:
            entries=[]
            for m in 'ABC':
                r=next(o for o in allr if o['key']==key and o['mode']==m and o['rep']==1)
                p=work/l/f'{key}-{m}-1'
                wave=rows(p/'wave.csv')
                it=trace(p)
                waves=[[[x[1]*.5,*[round(y*1000,6) for y in x[5:10]],round(x[4]*1000,6),int(x[3]>.001)] for x in wave if x[0]==phase] for phase in (1,2)]
                entries.append(dict(mode=m,state=r['state'],time=r['train_s'],data=waves,
                                    final=r['final'],iters=[[t['iteration'],round(t['dt_ms'],5),round(t['diff']*1000,6)] for t in it]))
            bundle[l][key]=entries
    template=Path(__file__).with_name('viewer.html').read_text(encoding='utf8')
    (out/'Паттерны.html').write_text(template.replace('/*RAW*/',json.dumps(bundle,separators=(',',':'))),encoding='utf8')

if __name__=='__main__':build(sys.argv[1:] or ['I','II','III'])
