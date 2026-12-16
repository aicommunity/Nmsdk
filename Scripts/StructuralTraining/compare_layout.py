"""Compare standalone Watch chart areas from two GuiLayoutAudit runs."""
from pathlib import Path
import sys, json, csv, statistics
old,new,dest=map(Path,sys.argv[1:])
dest.mkdir(parents=True,exist_ok=True)
rows=[]
all_metrics={}
for f in sorted(new.glob('*/metrics.json')):
    name=f.parent.name
    before=old/name/f.name
    now=json.loads(f.read_text(encoding='utf8'))
    all_metrics[name]=now
    if not before.exists() or 'plots' not in now: continue
    base=json.loads(before.read_text(encoding='utf8'))
    if base.get('dpr')!=now.get('dpr') or 'dpr' not in base:
        print('Skipped unmatched scale',name)
        continue
    assert len(base['plots'])==len(now['plots'])==8
    for a,b in zip(base['plots'],now['plots']):
        assert (a['grid'],a['count'])==(b['grid'],b['count'])
        if (a['width'],a['height'])!=(b['width'],b['height']):
            print('Skipped unmatched size',name,a['grid'])
            continue
        gain=100*(b['percent']/a['percent']-1)
        rows.append([name,a['grid'],a['count'],a['width'],a['height'],a['percent'],b['percent'],gain,
                     a['inner'],b['inner'],a['ms'],b['ms'],100*(b['ms']/a['ms']-1)])
assert rows
with (dest/'Watch.csv').open('w',encoding='utf-8-sig',newline='') as stream:
    writer=csv.writer(stream)
    writer.writerow('case grid cells width height before_percent after_percent gain_percent before_inner after_inner before_ms after_ms time_change_percent'.split())
    writer.writerows(rows)
(dest/'Layout.json').write_text(json.dumps(all_metrics,indent=2,ensure_ascii=False),encoding='utf8')
for case in sorted({r[0] for r in rows}):
    subset=[r for r in rows if r[0]==case]
    print(case,[(r[1],round(r[7],1)) for r in subset],round(statistics.median(r[-1] for r in subset),1))
