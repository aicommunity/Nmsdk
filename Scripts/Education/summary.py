"""Validate complete grids and compare the two independent solvers and graph readings."""
from pathlib import Path
import csv, sys
from projects import groups
folder=Path(sys.argv[1])

def rows(name):
    with (folder/name).open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))

data=rows('measurements.csv')
ref={(r['group'],r['cell']):float(r['independent']) for r in rows('independent.csv')}
assert len(data)==216 and len(ref)==36
with (folder/'convergence.csv').open('w',newline='') as f:
    w=csv.writer(f)
    w.writerow(['group','cell','unit','h500us','h250us','h125us','abs_delta_500_250',
                'abs_delta_250_125','independent','abs_error_independent','graph_approx','abs_error_graph'])
    for group,cases in groups.items():
        for name,*_ in cases:
            subset=[r for r in data if r['group']==group and r['cell']==name]
            values=[]
            for h in (0.5,0.25,0.125):
                pair=[r for r in subset if float(r['step_ms'])==h]
                assert len(pair)==2 and {r['run'] for r in pair}=={'1','2'}
                assert pair[0]['trace_sha256']==pair[1]['trace_sha256']
                values.append(float(pair[0]['measured']))
            a,b,c=values
            other=ref[group,name]
            graph=float(subset[0]['graph_approx'])
            w.writerow([group,name,subset[0]['unit'],*values,abs(a-b),abs(b-c),other,abs(c-other),graph,abs(c-graph)])
result=rows('convergence.csv')
for i in range(5,9):
    points=[p for p in result if p['group'].startswith(f'Fig{i}')]
    print(i,len(points),points[0]['unit'],*[round(max(float(p[k]) for p in points),7)
        for k in ('abs_delta_500_250','abs_delta_250_125','abs_error_independent','abs_error_graph')])
