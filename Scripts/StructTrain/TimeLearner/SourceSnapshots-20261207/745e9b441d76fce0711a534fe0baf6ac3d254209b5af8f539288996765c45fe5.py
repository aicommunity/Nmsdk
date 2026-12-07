from pathlib import Path
import hashlib,json,re
b=Path('C:/Projects/TimeLearnerWorker');p=b/'jobs/windows-terminal-physical-data8-native86-a4'
controls=b/'controls/terminal-physical-data8-native86-win-a4'
ids=json.loads((controls/'cohort.json').read_bytes())['expected_test_ids']
expected=sorted(x for x in ids if x.startswith(('RdkIntegralXml/','RdkXmlStorage/')))
assert len(ids)==86 and len(expected)==8
log=p/'native-gate/process/stdout.log'
with log.open('rb') as f:raw=f.read(65536)
text=raw.decode('utf-8',errors='replace');rows=[]
for status,case in re.findall(r'^\[\s*(RUN|OK|FAILED|SKIPPED)\s*\]\s+(Rdk(?:IntegralXml|XmlStorage)\.[A-Za-z0-9_]+)(?:\s|$)',text,re.MULTILINE):
 rows.append(dict(status=status,case=case.replace('.','/',1)))
passed=sorted(x['case'] for x in rows if x['status']=='OK')
assert sorted(x['case'] for x in rows if x['status']=='RUN')==expected
assert not any(x['status'] in ('FAILED','SKIPPED') for x in rows)
assert passed==expected
print(json.dumps(dict(kind='timelearner_native86_partial_rdk_regressions',schema_version=1,source_root='de5287ca0ae54dc1de9334992bec27c527543d6e',source_rdk='561986e9f336ee5914e2d119de90b005e06f3639',job='windows-terminal-physical-data8-native86-a4',cohort_count=86,checked_partial_cases=expected,partial_passed=len(passed),full_cohort_complete=False,final_junit_audit_completed=False,prefix_bytes=len(raw),prefix_sha256=hashlib.sha256(raw).hexdigest(),owned=json.loads((p/'native-gate/process/owned-process.json').read_bytes()),scientific_verdict=None)))
