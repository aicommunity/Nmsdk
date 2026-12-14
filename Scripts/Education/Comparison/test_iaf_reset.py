"""Verify the synthetic controls and every production trace from local archives."""
from iaf_reset import (root, dest, rates, grid, np, levels, fields, replay,
                       times, evaluate, spikes)
from iaf_feedback import cases
from test_project_controls import rows, digest


def test_exact_step():
    # Integrate the same two linear equations independently by RK4 on each interval.
    for tau in (0.001, 0.01):
        for cm in (1e-10, 1e-9):
            def rhs(m, v, u):
                return (u-m)/(0.001 if u else 0.005), (-0.07-v)/tau+m/(86e6*cm)
            for hz in rates:
                pulse = [1.,1.,0.,0.,0.,1.,0.]
                calc = replay(pulse,hz,(cm,tau,-.08),len(pulse)+1,True)
                m, v = 0., -0.07
                h = 1/(hz*256)
                for k, u in enumerate(pulse):
                    for _ in range(256):
                        a, b = rhs(m,v,u)
                        c, d = rhs(m+h*a/2,v+h*b/2,u)
                        e, f = rhs(m+h*c/2,v+h*d/2,u)
                        g, j = rhs(m+h*e,v+h*f,u)
                        m += h*(a+2*c+2*e+g)/6
                        v += h*(b+2*d+2*f+j)/6
                    assert abs(v-calc[k,0]) < 1e-13


def test_reset():
    expected = rows('IaF-Reset')
    actual = evaluate()
    assert len(expected) == len(actual) == 160
    for row, calc in zip(expected, actual):
        for key, value in zip(row, calc, strict=True):
            if key == 'max_error_au':
                assert abs(float(row[key])-value) < 1e-13
            else:
                assert row[key] == ('' if value is None else str(value))


def test_feedback():
    params = levels()
    records = {(int(r['Hz']),r['parameter'],r['bits']): r for r in rows('IaF-Controls')}
    assert len(records) == 120
    for hz in rates:
        with np.load(root/dest/f'Factorial-{hz}.npz') as original, np.load(root/dest/f'NoFeedback-{hz}.npz') as off:
            assert np.array_equal(off['pulse'],original['pulse'])
            t = times(off,hz)
            for bits in grid:
                p = [float(params['C'+bit][field]) for field,bit in zip(fields,bits)]
                a = off[bits]
                expected = replay(off['pulse'][:,2].tolist(),hz,p,len(t)+1,False)
                assert np.array_equal(a,expected)
                events = spikes(a[:,1],t)
                assert len(events) == int(bits[:2]!='10') == a[-1,1]
                for key, (_, value) in cases.items():
                    r = records.pop((hz,key,bits))
                    trace = a if key == 'FeedbackGain' else original[bits]
                    assert value == r['value'] and digest(trace) == r['both_sha256']
                    assert np.count_nonzero(trace[:,1]) == int(r['high_ticks'])
                    assert len(spikes(trace[:,1],t)) == int(r['count'])
                    first = np.flatnonzero(np.any(trace != original[bits],axis=1))
                    if len(events) and key == 'FeedbackGain':
                        assert t[first[0]] == float(r['first_difference_ms']) == events[0]+2000/hz
                    else:
                        assert not len(first) and not r['first_difference_ms']
    assert not records


if __name__ == '__main__':
    test_exact_step()
    test_reset()
    test_feedback()
    print('IaF reset and feedback controls passed')
