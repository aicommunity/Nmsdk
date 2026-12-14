"""Compare scenario keys across four recorded source variants, per decision."""
import csv
from collections import Counter
from pathlib import Path

base = Path('Docs/Audit/Branch-History')
def read(name):
    with (base/(name+'.csv')).open(encoding='utf-8-sig') as f:
        return list(csv.DictReader(f))

sources=read('Alternative-Sources')
decisions=read('Alternative-Fixes')
index={}
cases=[]
def register(key, kind, evidence, labels='', count='', scores=''):
    assert key not in index and (base/evidence).is_file(),key
    index[key]=[kind,evidence,labels,count,*list(scores or ['']*4)]

def check(key, name, field, labels, fields, expect, predicate, kind='common', include=None, records=None):
    groups=[]
    for label in labels.split():
        entries={}
        for row in (read(name) if records is None else records):
            if row[field]!=label or (include is not None and not include(row)):
                continue
            case=tuple(row[f] for f in fields.split())
            assert case not in entries,(name,label,case)
            entries[case]=int(predicate(row))
        groups.append(entries)
    shared=set.intersection(*(set(g) for g in groups))
    assert len(groups)==4 and len(shared)==expect,(name,len(shared))
    assert all(len(g)==expect for g in groups[:3])
    scores=[sum(g[c] for c in shared) for g in groups]
    assert scores[-1]==expect,(key,scores)
    for c in sorted(shared):
        cases.append([key,name,'/'.join(c),*[g[c] for g in groups]])
    register(key,kind,name+'.csv',labels,expect,scores)


def passed(r):
    return r.get('result',r.get('pass')) in ('True','pass')

standard='base parallel current selected'
check('1699d365b9','Resize-Control','version',standard,'scenario',1,passed)
for key in ('d27ba4c565','c7f296cd06'):
    check(key,'Pause-Overlap','revision',f'f0d6078d0a {key} 29a574885d f78abae3af49',
          'repeat all stalled',12,lambda r: r['self_waits']==r['self_warnings']=='0' and
          r['external_waits']==r['last_sample']=='1' and r['external_warnings']==r['stalled'] and
          int(r['samples_at_return'])==1-int(r['stalled']) and int(r['other_running'])==1-int(r['all']))
for key in '561986e9f3 2732a08a83 1ae99fef95 1baf0a7956 cb6fe50da9 8ebf64dd39 da4f2b9ef6'.split():
    check(key,'XML-Alternatives','revision',f'f0d6078d0a {key} 29a574885d f78abae3af49',
          'suite test',14,passed)

def typed_read(row):
    import re
    n=int(row['text']) if re.fullmatch(r'-?[0-9]+',row['text']) else 17
    return (row['roundtrip']=='pass' and
            int(row['read_int'])==(n if -2**31<=n<2**31 else 17) and
            int(row['read_unsigned'])==(n if 0<=n<2**32 else 17))

for key in ('26129caa57','99c58b01bb'):
    check(key,'Portable-Compare','revision',f'f0d6078d0a {key} 29a574885d f78abae3af49',
          'scenario',76,typed_read,'related')
    records={r['scenario']:r for r in read('Portable-Compare') if r['revision']==key}
    for name in ('scalar_Type','scalar_elemType','scalar_elemVecType','unknown'):
        assert records[name]['nominal']=='1'
    for name in ('scalar_Label','value','kind','extent','wrong_sign','unknown_other'):
        assert records[name]['nominal']=='0'
    for name in ('matrix','vector','array'):
        assert records[name]['nominal']==str(int(key=='26129caa57'))
    if key=='26129caa57':
        assert records['wrong_path']['contract']==records['wrong_sign']['contract']=='0'
        assert records['i_long long_32_2147483648']['contract']=='0'
        assert records['i_int_32_2147483648']['contract']=='1'
        assert records['j_unsigned int_32_4294967296']['contract']=='1'
for key,variant in [('5adbd00115','Parallel'),('6f8342a5d7','Both')]:
    check(key,'Timing-Results','mode',f'Base {variant} Current Final','case cycle Hz ticks',8,passed)
check('460e2f3ce9','Calculation-Completion','version','base stepping scope selected','case',13,passed)
check('2cfda44d73','Component-Moves','version',standard,'method size cases',12,lambda r:r['cases']==r['passed'])
check('3b0b124e','Continuous-History','version',standard,'threshold first repeat',30,passed)
check('5834f28125','Duration-History','version',standard,'enabled parent hz event child',256,passed)
check('3bae74719e','Console-Interval','version',standard,'save exit_cli exit_ini save_failure nested interval',40,passed)
check('0dbfb27e07','Console-Finish','version',standard,'save exit_cli exit_ini save_failure nested expected_code',20,passed)
check('9d8bac51ca','Reset-Outputs','version','Base Parallel Current Final','case Hz neuron observations',18,
      lambda r:r['first_vs_second']==r['second_vs_third']==r['cold_vs_current']=='0')
check('c346ff7505','Ini-Tests','version','before parallel current final','test_id test',8,passed)
pulse='../Neuron-Models-Comparison/Results/PulseEvents/Traces'
historical=read(pulse)
isolated=read('Event-Factorial')
by_case={}
for r in historical+isolated:
    assert (r['times_s']==r['expected_s'])==(r['equal']=='True')
    k=tuple(r[t] for t in ('test','stage','signal','end_s','expected_s'))
    group=by_case.setdefault(k,{})
    assert r['variant'] not in group
    group[r['variant']]=r
assert len(by_case)==1410
for k,g in by_case.items():
    assert len({r['level'] for r in g.values()})==1
    assert g['Both']['times_s']==g['Parallel']['times_s']
    multi=k[2]=='Multi'
    assert g['Neither']['times_s']==g['Zone' if multi else 'Generator']['times_s']
    assert g['Both']['times_s']==g['Generator' if multi else 'Zone']['times_s']
for key,variant in [('f974a15291','Partial'),('d9b6d1529a','Generator'),('1de63d057c','Zone')]:
    check(key,pulse if variant=='Partial' else 'Event-Factorial','variant',
          f'Base {variant} Current Final','test stage signal end_s expected_s',
          1410,lambda r:r['times_s']==r['expected_s'],records=historical+isolated)
for key,table in [('b34223ef11','Vector-Four'),('4ddc162f4c','Shape-Sources')]:
    names=('before alternative first_fix reviewed' if table=='Vector-Four' else standard)
    result={r.get('state',r.get('variant')):r.get('compiler_exit',r.get('compilation_exit')) for r in read(table)}
    assert result['alternative' if table=='Vector-Four' else 'parallel']!='0'
    assert result[names.split()[-1]]=='0'
    register(key,'compile',table+'.csv',names)

for key in ('95b0a2a353','70227d8989','e037c56f18'):
    pairs={(r['old_path'],r['candidate']) for r in read('Bin-Blob-Review') if r['commit'].startswith(key)}
    assert pairs and pairs=={(s['path'],s['reviewed_path']) for s in sources if s['commit']==key}
    check(key,'Bin-Stages','stage','before alternative first_fix current','source candidate kind properties',
          {'95b0a2a353':101,'70227d8989':2,'e037c56f18':56}[key],passed,kind='config',
          include=lambda r:r['commit']==key and r['action']=='restore')

check('7350f11a6c','Synapse-Instances','version','75dfada3ec 7350f11a6c 50e3814 cdbd9a2322',
      'enabled k order cell',120,lambda r:r['cache_ok']=='True',
      include=lambda r:r['profile']=='default' and r['step']=='0')
check('c4ab1d2beb','Synapse-Instances','version','871097806f c4ab1d2beb 50e3814 cdbd9a2322',
      'profile enabled k order cell step',960,lambda r:r['properties_ok']=='True')

check('8802d5de','Zone-Setters','version','0d5f11094 8802d5de 50e3814 cdbd9a2322',
      'initial_flag requested_flag order requested_s',28,passed)

check('52a5132633','Ini-Rename','revision','f0d6078d0a 52a5132633 29a574885d f78abae3af49',
      'section indent gap later replacement',48,passed)

for key,family,count in [('f50c5341b9','Fast',128),('780ffc7fee','Asym',432)]:
    check(key,'Pack-Checks','version','parent parallel current selected',
          'profile phase property',count,passed,include=lambda r:r['family']==family)

check('8c04814f74','Preinh-Registration','version','02c89326bd 8c04814f74 current selected',
      'phase property',16,lambda r:float(r['value'])==(2.5e-10 if r['property'].endswith('.Capacity') else .002),
      include=lambda r:r['phase']!='first' and r['property'].endswith(('.Capacity','.DissociationTC')))

check('272cb92390','Static-Restore','version',standard,'cls node reverse initial cycle',144,passed)

check('746ea9ffe5','Membrane-Children','version',standard,'side target operation child_state owner_state',120,passed)

check('e2757148a6','Membrane-Wiring','version',standard,'role state count',144,lambda r:r['pass']=='True')

for key in ('aaa8b9e159','5423fc3207','a81073c4af'):
    check(key,'Order-History','revision',f'0d5f11094 {key} 50e3814 407c2d6b57',
          'disabled mode ns nd lt order replaced iteration',1728,passed)

check('b0a31b889c','Numeric-Tags','revision','f0d6078d0a 1812624ff7 29a574885d f78abae3af49',
      'file stage',30,passed)

check('4d93d8df09','Editor-Results','version','f0d6078d0a 4d93d8df09 29a574885d selected',
      'suite test',9,passed)

check('c7d2b19b26','Console-Duration-Four','version',standard,'case',17,passed)

assert len(index)==len(decisions)==46
assert set(index)=={r['commit'] for r in decisions}=={r['commit'] for r in sources}
def save(name,header,rows):
    with (base/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(header.split())
        w.writerows(rows)

save('Alternative-Coverage','commit issue kind evidence variants common_cases base_pass alternative_pass current_pass selected_pass',
     [[r['commit'],r['issue'],*index[r['commit']]] for r in decisions])
save('Alternative-Cases','commit protocol scenario base_pass alternative_pass current_pass selected_pass',cases)
print(Counter(v[0] for v in index.values()),len(cases))
