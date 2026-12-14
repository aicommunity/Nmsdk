"""Index the matched 2022 protocols and distinct project controls without pooling them."""
from factory_response import out, folder, rates, table, names
from table2022_results import rows
from table2022_widths import previous

fields='family registration series settings implementation stimulus Hz cases source'
families=('IaF','Bio','Bio2')


def coverage():
    records=[]
    controls=rows(out.parent/'Measurements.csv')
    factory=rows(out/'Response.csv')
    base=out.parents[1]/'Table2022'
    for family in families:
        for hz in rates:
            sample=[r for r in factory if r['id']==family and r['variant']=='Full'
                    and r['input']=='exc' and int(r['Hz'])==hz]
            assert len(sample)==1
            records.append([family,names[family],'C0','Full',family,'pair',hz,1,'Response.csv'])
            if hz>8000:continue
            for profile in ('C1','C4'):
                sample=[r for r in controls if r['family']==family and r['profile']==profile
                        and int(r['Hz'])==hz]
                assert len(sample)==1
                records.append([family,names[family],profile,profile,family,'pair',hz,1,'../Measurements.csv'])
    for hz in rates:
        src=('Common64/' if hz==64000 else '')+'Measurements.csv'
        measurements=[r for r in rows(base/src) if int(r['Hz'])==hz and r['profile'] in ('C2','C3')]
        groups={r['group'] for r in measurements}
        assert len(groups)==9
        for g in sorted(groups):
            previous(g,hz)
        def cases(profile,impl):
            keys=[(r['group'],r['case']) for r in measurements
                  if r['profile']==profile and r['implementation']==impl]
            assert len(keys)==len(set(keys))
            return set(keys)
        all_cases=cases('C2','MATLAB')
        assert len(all_cases)==36
        for profile in ('C2','C3'):
            assert all_cases==cases(profile,'MATLAB')==cases(profile,'Article')
            for family in families:
                expected={k for k in all_cases if (k[1]=='IaF')==(family=='IaF')}
                assert len(expected)==(1 if family=='IaF' else 35)
                for series,impl in [(profile,family),('C5',family+'Midpoint')]:
                    assert cases(profile,impl)==expected
                    records.append([family,names[family],series,profile,impl,'single',hz,len(expected),
                                    '../../Table2022/'+src])
    return sorted(records)


if __name__=='__main__':
    if not __debug__: raise RuntimeError('Assertions required')
    result=coverage()
    table(folder+'/Coverage',fields,result)
    print(len(result),sum(r[-2] for r in result))
