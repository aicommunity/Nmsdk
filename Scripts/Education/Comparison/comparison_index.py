"""Cross-reference measurement rows with the two saved MATLAB runs for each series."""
import csv
from pathlib import Path
from collections import defaultdict

root=Path('Docs/Audit/Neuron-Models-Comparison')
def read(path):
    with (root/path).open(encoding='utf-8-sig',newline='') as stream:
        return list(csv.DictReader(stream))

def build():
    archive={r['series']:r['archive'] for r in read('MATLAB/Direct/Archive-Index.csv')}
    assert len(archive)==113
    supplement={r['series']:r['archive'] for r in read('MATLAB/Direct/Archive-Supplement.csv')}
    assert len(supplement)==73 and archive.keys().isdisjoint(supplement)
    archive.update(supplement)
    neu12={r['series']:r['archive'] for r in read('MATLAB/Direct/Archive-NEU12.csv')}
    assert len(neu12)==16 and archive.keys().isdisjoint(neu12)
    archive.update(neu12)
    groups=defaultdict(list)
    def add(source,row,paper,variant,hz,impl,series,metric,passed):
        assert series in archive and passed in ('True','False')
        key=(paper,variant,int(hz),impl,series,archive[series],metric,source)
        groups[key].append((row,passed=='True'))
    for src,metric in [('N01-Nonlinear/Comparison','timing_pass'),
                       ('N01-Nonlinear/Comparison-Tight','timing_pass'),
                       ('Inertia/Comparison','pass_events'),('Midpoint/Comparison','response_pass')]:
        path='Results/'+src+'.csv'
        for i,r in enumerate(read(path),2):
            if src.startswith('N01'):paper,variant='N01','V01Midpoint'
            elif src.startswith('Inertia'):paper,variant=('N03' if r['group'].startswith('N03') else 'N02'),'Inertia'
            else:
                if r['stage']!='4':continue
                paper,variant='2022','S4'
            add(path,i,paper,variant,r['cpp_Hz'],r['implementation'],r['series'],metric,r[metric])
    frame='Results/2015/Frame/'
    series={(r['group'],r['Hz']):r['matlab_series'] for r in read(frame+'Inputs.csv')}
    path=frame+'NativeEdges/Three-Way.csv'
    for i,r in enumerate(read(path),2):
        if r['first']!='MATLAB':continue
        impl={'fixed':'PulseLib-iteration','delay':'PulseLib-delay','cuts':'CoupledCells-cuts',
              'article':'CoupledCells'}[r['second']]
        for metric in ('pass_events','all_spikes'):
            passed=r['pass_events'] if metric=='pass_events' else str(
                int(r['count1'])==int(r['count2'])==int(r['paired_0p25ms']))
            add(path,i,'2015',r['group'],r['Hz'],impl,series[r['group'],r['Hz']],metric,passed)
    path='Results/Multistate/Comparison.csv'
    for i,r in enumerate(read(path),2):
        add(path,i,'N02','Multistate',r['Hz'],r['implementation'],'014-'+r['mode']+'-0','passed',r['passed'])
    path='Results/N03-Source/Resolution/Comparison.csv'
    resolution=read(path)
    assert len(resolution)==192
    for i,r in enumerate(resolution,2):
        for metric in ('standard','all_events'):
            add(path,i,'N03','Resolution',r['Hz'],r['method'],'015-'+r['mode']+'-0',metric,r[metric])
    for file in ('Comparison','GridComparison'):
        path='Results/NEU12/'+file+'.csv'
        for i,r in enumerate(read(path),2):
            variant='Afferent-'+r.get('phase','common-grid')
            add(path,i,'N03',variant,r['Hz'],r['method'],'015-'+r['mode']+'-0','passed',r['passed'])
    rows=[]
    for key,items in sorted(groups.items()):
        rows.append([*key,len(items),sum(p for _,p in items),' '.join(str(i) for i,_ in items)])
    assert sum(r[-3] for r in rows)==48*2+304+360+2*28+18+2*len(resolution)+54
    assert len(archive)==202 and len(rows)==150+18+len(resolution)+54 and len({r[4] for r in rows})==50
    for src,all_count,subset_count in [('Comparison',40,18),('Comparison-Tight',48,22)]:
        records=[r for r in rows if r[7]=='Results/N01-Nonlinear/'+src+'.csv']
        for hz,n,passed in [(None,48,all_count),(32000,22,subset_count)]:
            selected=[r for r in records if hz is None or r[2]==hz]
            assert (sum(r[-3] for r in selected),sum(r[-2] for r in selected))==(n,passed)
    with (root/'Comparison-Index.csv').open('w',encoding='utf8',newline='') as stream:
        out=csv.writer(stream,lineterminator='\n')
        out.writerow('publication profile cpp_Hz implementation series archive metric table compared passed lines'.split())
        out.writerows(rows)
    print(len(rows),'groups across',len({r[4] for r in rows}),'MATLAB series')
if __name__=='__main__':build()
