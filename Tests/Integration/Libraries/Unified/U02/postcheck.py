"""Independent check of the recorded 2026-12-29 M40 run after the wrapper failed.
Specific to the original files. New runs must use audit.py with exit code zero.
"""
from pathlib import Path
import csv
import hashlib
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from collections import Counter

assert sys.platform=='linux' and not sys.flags.optimize
original = Path('logs/native')
stage = Path('work/native')
out = Path('summary/native02')
out.mkdir()
sha = lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
prior = Path('logs/fronts/run.sh')
current = Path('tools/run.sh')
assert (original/'exit').read_text().strip()=='2'
assert sha(original/'run.txt')=='813b0f31af3632921e04b2278e7c0754a305da4d5dfa10971ef3bf592afeeb0c'
record = (original/'run.txt').read_text().splitlines()
assert 'unexpected EOF' in record[-1] and record[-1].startswith('tools/run.sh: line 53:')
assert sorted(line.split()[:2] for line in record[-10:-1])==[[f'shard{i:02d}','0'] for i in range(1,10)]
for line in (original/'tools.sha256').read_text().splitlines():
    digest,name = line.split('  ')
    assert sha(prior if name=='tools/run.sh' else Path(name))==digest
assert sha(prior)=='26bd87acf662c46fe5be6f049148954594ec621aed126628a8c113bcdf165ced'
assert sha(current)=='6ebfd2189615fbf80f665683661fb1d9897e127f23c645bb261eb2b6880c4dbe'
for script in (prior,current):
    subprocess.run(['bash','-n',script],check=True)
    assert script.read_text().splitlines()[51:]==['esac','cd ..','sha256sum --quiet -c frozen.sha256']
# Perform the missed last check, then verify every recorded link input.
for check in ['frozen.sha256',stage/'build.sha256']:
    subprocess.run(['sha256sum','-c','--quiet',check],check=True)
for path in ('Test_PulseLib_Main.cpp','Test_PulseLib_LearnerModes.cpp'):
    assert sha(Path('work/src/Tests/Integration/Libraries')/path)==sha(Path('frozen')/path)
for path in ('patterns.csv','expected.csv','stages.csv','README.md'):
    assert sha(Path('work/src/Tests/Integration/Data/LearnerModes')/path)==sha(Path('frozen')/path)

def read(path):
    with path.open(newline='') as stream:
        return list(csv.DictReader(stream))

assert sha(Path('work/measured.csv'))=='0b40e62a74f94a47e6c695d4f86e223c55888577abf64f27597d1dc995c46b70'
measured = {(r['set'],r['key']):r for r in read(Path('work/measured.csv'))
            if r['set'] not in ('order150','all150')}
ref = read(Path('frozen/expected.csv'))
assert len(ref)==449 and len(measured)==143 and measured.keys()=={(r['set'],r['key']) for r in ref[:143]}
for r in ref[:143]:
    assert all(r[k]==v for k,v in measured[r['set'],r['key']].items())
totals = 0
covered = {}
evidence = {}
for i in range(1,10):
    sub = stage/f'shard{i:02d}'
    assert (sub/'exit').read_text()=='0'
    xml = ET.parse(sub/'tests.xml')
    evidence[sub.name] = sha(sub/'tests.xml')
    assert all(xml.getroot().get(key)=='0' for key in ('failures','errors','disabled'))
    assert xml.getroot().get('tests')=='50' and len(list(xml.iter('testcase')))==50
    for case in xml.iter('testcase'):
        assert case.get('status')=='run' and case.get('result')=='completed' and not list(case)
        if case.get('name')=='ReferenceTotals':
            assert case.get('classname')=='LearnerModesData'
            totals += 1
            continue
        idx = int(re.fullmatch('StructureAndIterations/([0-9]+)',case.get('name'))[1])
        assert idx not in covered and case.get('classname')=='Reference/LearnerModesRun'
        r = ref[idx]
        assert case.get('value_param')=='{set}/{key}/{step}/order{order}'.format(**r)
        covered[idx] = dict(index=idx,shard=i,reference='measured' if idx<143 else 'predicted',
                            parameter=case.get('value_param'),expected_N=r['N'],passed=1)
assert totals==1 and sorted(covered)==list(range(449))
with (out/'cases.csv').open('x',newline='') as stream:
    writer = csv.DictWriter(stream,fieldnames=list(covered[0]))
    writer.writeheader()
    writer.writerows(covered[i] for i in sorted(covered))
report = dict(launcher_exit=2,missed_checksum_performed=True,shards_passed=9,auxiliary=totals,
              matched_presentations=[sum(int(r['N']) for r in group) for group in (ref[:143],ref[143:])],
              cases=Counter(r['set'] for r in ref),xml=evidence,binary=sha(stage/'runtime/Uni02'))
(out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
print(report['cases'],report['matched_presentations'],report['binary'])
