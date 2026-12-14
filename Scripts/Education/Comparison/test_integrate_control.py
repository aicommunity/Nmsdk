"""Validate the full archived IF/LIF controls, including boundary cases."""
from integrate_compare import compare, out, readrows, np
from integrate_replay import measure, integrate, cells, exact, charge


def verify(tables):
    for name,(header,records) in tables.items():
        saved=readrows(out/(name+'.csv'))
        assert list(saved[0])==header.split()
        for row,values in zip(saved,records,strict=True):
            for value,observed in zip(values,row.values(),strict=True):
                if isinstance(value,(float,np.floating)):
                    assert np.isclose(value,float(observed),atol=1.e-24,rtol=1.e-12)
                else:
                    assert ('' if value is None else str(value))==observed


def test_integrators():
    verify(measure())
    assert charge(.1)==(0.,0.)
    assert charge(.4)[0]<cells['Factory']['C']*(cells['Factory']['Upr']-cells['Factory']['U0'])
    assert len(exact(cells['Matched']))==2 and len(exact(cells['Rest']))==6
    v,e=integrate(np.ones(2),2000,dict(C=1.,U0=0.,Upr=.0005))
    assert np.array_equal(v,[.0005,0.]) and np.array_equal(e,[.001])


def test_isolation():
    tables=compare()
    verify(tables)
    for hz in [32000,64000,128000]:
        with np.load(out/f'Isolation-{hz}.npz') as raw:
            columns=raw['columns']
            a,b=[dict(zip(columns,raw[k].T)) for k in ['pair','single']]
            slot=slice(3*hz//10,None)
            assert max(abs(a['current'][slot]-b['current'][slot]))<1e-22
            assert np.array_equal(a['Matched'][hz//10:hz//5],b['Matched'][slot])
            assert a['Matched'][slot.start-1]>b['Matched'][slot.start-1]
            assert np.array_equal(a['level'][slot],b['level'][slot])
        subset=[r for r in tables['Isolation'][1] if r[0]==hz]
        lats={(r[1],r[2]):r[6] for r in subset}
        assert 3.<lats['single','Matched']-lats['pair','Matched']<4.
        for key in ['MATLAB','PulseLib','NArticleNeuron']:
            assert abs(lats['pair',key]-lats['single',key])<.001


if __name__=='__main__':
    test_integrators()
    test_isolation()
    print('IF/LIF controls passed')
