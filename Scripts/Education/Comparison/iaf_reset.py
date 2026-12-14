"""Independent replay for the registered single-input IaF. Times in seconds."""
from math import exp, expm1
from iaf_controls import fields, grid, levels, rates, plan, dest, np, root, table
from test_project_controls import times, spikes


def replay(pulse, hz, params, delay, exact):
    cm, tau, reset = params
    rest = -0.07
    v, m, due, high = rest, 0., -1, False
    dt = 1/hz
    out = np.empty((len(pulse), 2))
    for k, u in enumerate(pulse):
        s = 0.001 if u else 0.005
        if exact:
            # Closed form convolution of the exponential mediator with the leak.
            a = exp(-dt/tau)
            r = 1/tau - 1/s
            conv = a * (expm1(dt*r)/r if r else dt)
            v = rest+(v-rest)*a + (u*tau*(-expm1(-dt/tau))+(m-u)*conv)/(86e6*cm)
            m = u+(m-u)*exp(-dt/s)
        else:
            m += (u-m)/(s*hz)
            v += dt*(-v/tau+rest/tau+(1/86e6*m)/cm)
        if k == due:
            v = reset
        if v >= -0.055 and not high:
            due = k+delay
            high = True
        elif v < rest:
            high = False
        out[k] = v, high
    return out


def evaluate():
    values = levels()
    records = []
    for hz in rates:
        with np.load(root/dest/f'Factorial-{hz}.npz') as data:
            t = times(data, hz)
            pulse = data['pulse'][:, 2].tolist()
            for bits in grid:
                params = [float(values['C'+bit][field]) for bit, field in zip(bits, fields)]
                observed = data[bits]
                for exact in (False, True):
                    for mode, delay in [('ticks',2), ('fixed',hz//1000)]:
                        calc = replay(pulse, hz, params, delay, exact)
                        err = abs(calc[:, 0]-observed[:, 0]).max()
                        mismatch = np.count_nonzero(calc[:, 1] != observed[:, 1])
                        events = spikes(calc[:, 1], t)
                        if not exact and mode == 'ticks':
                            assert err < 1e-13 and not mismatch, (hz,bits,err,mismatch)
                            assert np.count_nonzero(observed[:,1]) == 2*len(events)
                        records.append([hz, bits, 'exact' if exact else 'Euler', mode,
                                        delay, delay*1000/hz, len(events), events[0] if len(events) else None,
                                        err, mismatch, ';'.join(map(str,events))])
    return records


if __name__ == '__main__':
    rows = evaluate()
    table(dest+'IaF-Reset','Hz bits integration reset ticks delay_ms count first_ms max_error_au unequal_level_samples times_ms',rows)
