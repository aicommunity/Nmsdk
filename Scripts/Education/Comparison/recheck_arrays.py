"""Keep the earlier full-registry ledgers. Report only changes since the scalar repair."""
from nested_arrays import rows,write,Path,sys,Counter,hashlib
import recheck

def verify(base,cable=False,ini=False):
    assert not (cable and ini)
    key='Ini-' if ini else 'Cable-' if cable else 'Array-'
    old=rows('Configuration-Decisions')
    def compare(name,header,values):
        if name=='Configuration-Decisions':
            keys=header.split()
            change=[];stats=Counter()
            assert len(old)==len(values)==21770
            for before,v in zip(old,values):
                r=dict(zip(keys,v))
                assert r['project']==before['project'] and r['xpath']==before['xpath']
                stats[r['action'],r['full_status']]+=1
                a,b=before['full_profile'],r['full_profile']
                if (b is None and not a) or (a and b is not None and float(a)==b):continue
                change.append([r['project'],r['xpath'],r['action'],before['repaired'],a,b,before['full_status'],r['full_status']])
            write(key+'Scalar-Delta','project xpath action input prior_save final_save prior_status final_status',change)
            print('Different scalar results:',len(change),stats)
        elif name!='Disputed-Values':
            write(key+name,header,values)
    recheck.write=compare
    recheck.check(base)
    assert len(rows(key+'Full-Profile'))==76
    assert all(r['exit']=='0' and not r['missing_classes'] for r in rows(key+'Full-Profile'))
    assert not rows(key+'Nonfinite-Profile')
    if cable:
        assert rows('Cable-Scalar-Delta')==rows('Array-Scalar-Delta')
        assert [r['project'].split('\\')[-1] for r in rows('Cable-Full-Profile') if r['invalid_cable_grids']]==['CableNeuronMulti_Lengths','CableNeuronParametersTest']
    if ini:
        for suffix in ['Scalar-Delta','Full-Profile','Nonfinite-Profile']:
            assert rows('Ini-'+suffix)==rows('Cable-'+suffix),suffix
    print('Console:',hashlib.sha256(recheck.exe.read_bytes()).hexdigest())

if __name__=='__main__':verify(Path(sys.argv[-1]).resolve(),'--cable' in sys.argv,'--ini' in sys.argv)
