"""One-factor production console checks on all eight measured IaF settings."""
from iaf_controls import (Path, sys, np, config, observe, grid, levels, read, save,
                          execute, hashlib, root, dest, table, plan, rates)
from iaf_reset import replay, fields, times, spikes

cases = {'FeedbackGain': ('Soma1', '0'), 'PulseLength': ('LTZone', '0.003'),
         'TRef': ('Soma1.ExcChannel', '0.006')}


def main(exe, base):
    base.mkdir(exist_ok=False)
    binary = hashlib.sha256(exe.read_bytes()).hexdigest()
    rows = []
    for hz in rates:
        with np.load(root/dest/f'Factorial-{hz}.npz') as original:
            t = times(original, hz)
            for key, (node, value) in cases.items():
                values = levels()
                for trial in (1, 2):
                    d = base/str(hz)/key/str(trial)
                    config(d, hz, values)
                    for file in ('Model_00.xml', 'Parameters_00.xml'):
                        doc = read(d/file)
                        for bits in grid:
                            item = doc.find('Model/Components/Cell'+bits+'/Components/'+
                                            node.replace('.', '/Components/')+'/Parameters/'+key)
                            assert float(item.text) != float(value)
                            item.text = value
                        save(d/file, doc)
                    execute(exe,d,['-s','-t',str(plan['duration_s']),'-S','-x'],d/'run.log')
                    for profile in values.values():
                        profile[node+'.'+key] = format(float(value), '.17g')
                    data = observe(d,hz,values)
                    if trial == 1:
                        first = data
                    else:
                        for k in data:
                            assert data[k].tobytes() == first[k].tobytes()
                assert np.array_equal(data['pulse'], original['pulse'])
                for bits in grid:
                    a = data[bits]
                    b = original[bits]
                    diff = np.flatnonzero(np.any(a != b,axis=1))
                    if key == 'FeedbackGain':
                        params = [float(values['C'+bit][field]) for field, bit in zip(fields, bits)]
                        pred = replay(data['pulse'][:,2].tolist(),hz,params,len(t)+1,False)
                        assert np.array_equal(a, pred), (hz,bits,np.max(abs(a-pred)))
                    else:
                        assert not diff.size, (hz,bits,key)
                    events = spikes(a[:,1],t)
                    rows.append([hz,key,value,bits,len(events),sum(a[:,1]>0),
                                 t[diff[0]] if diff.size else None,hashlib.sha256(a.tobytes()).hexdigest(),binary])
                if key == 'FeedbackGain':
                    np.savez_compressed(root/dest/f'NoFeedback-{hz}.npz',**data)
                print(hz,key,flush=True)
    table(dest+'IaF-Controls','Hz parameter value bits count high_ticks first_difference_ms both_sha256 console_sha256',rows)


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True), Path(sys.argv[2]).resolve())
