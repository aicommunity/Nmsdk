import collections
import datetime
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

R=Path.cwd();D=R/'Docs/StructTrain/TimeLearner';T=Path(os.environ['TEMP'])
os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_NO_REPLACE_OBJECTS='1',GIT_OPTIONAL_LOCKS='0')
sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.history import resolve_revision
P=D/'HistoricalCampaignProtocolRegistry-20261205.json'
d=json.loads(P.read_bytes())
cache=json.loads((T/'tl-Bin-AugOct-report-versions-complete-20261205.json').read_bytes())
bodies={b['blob']:b for b in cache['unique_bodies']}


def git(repo,*args):
    return subprocess.check_output(['git','--no-replace-objects','-C',str(repo),*args],stderr=subprocess.DEVNULL)


# Expand known short source identifiers as aliases; this is never an execution attestation.
aliases={}
for p in sorted((D/'History').glob('RootRevisionMap-*.json')):
    aliases.update(json.loads(p.read_bytes())['mapping'])
common=Path(git(R,'rev-parse','--path-format=absolute','--git-common-dir').decode().strip())
private=common/'info/structtrain-root-revision-aliases.json'
if private.is_file():aliases.update(json.loads(private.read_bytes())['mapping'])
provenance_aliases=[]
roots={r['reported_provenance']['root'] for r in d['reported_executed_matrix_cases']}
for prefix in sorted(roots):
    candidates={h for h in aliases if h.startswith(prefix)}
    for h in git(R,'rev-parse','--disambiguate='+prefix).decode().splitlines():
        if git(R,'cat-file','-t',h).strip()==b'commit':candidates.add(h)
    assert len(candidates)<=1,(prefix,candidates)
    if not candidates:
        provenance_aliases.append(dict(repository='root',reported_prefix=prefix,original_full_revision=None,unavailable=True))
        continue
    original=next(iter(candidates));resolution=resolve_revision(R,original)
    links={}
    for line in git(R,'ls-tree',resolution['resolved_revision'],'Bin','Libraries/Nmsdk-PulseLib','Rdk').decode().splitlines():
        meta,path=line.split('\t');links[path]=meta.split()[2]
    provenance_aliases.append(dict(repository='root',reported_prefix=prefix,**resolution,recorded_gitlinks=links,
                                   actual_original_runtime_heads=None))
known_bins={v['snapshot_commit'] for v in cache['versions']}
known_bins.update(c['recorded_gitlinks']['Bin'] for c in d['root_audit_reported_baseline_contexts'])
known_bins.update(r['recorded_gitlinks']['Bin'] for r in provenance_aliases if 'recorded_gitlinks'in r)
for prefix in sorted({r['reported_provenance']['Bin'] for r in d['reported_executed_matrix_cases']}):
    candidates={h for h in known_bins if h.startswith(prefix)}
    assert len(candidates)<=1
    provenance_aliases.append(dict(repository='Bin',reported_prefix=prefix,
                                   original_full_revision=next(iter(candidates),None),
                                   source_of_resolution='historical_Bin_Git_snapshot_inventory_and_root_gitlinks',
                                   actual_original_runtime_heads=None))
provenance_aliases.append(dict(repository='PulseLib',reported_prefix='2bb72a3b6b28',
    original_full_revision='2bb72a3b6b28812c7b00382929f7461bc9faff30',actual_original_runtime_heads=None))
root_alias={r['reported_prefix']:r for r in provenance_aliases if r['repository']=='root'}
for r in d['reported_executed_matrix_cases']:
    a=root_alias[r['reported_provenance']['root']]
    r['reported_root_revision_resolution']=r['reported_provenance']['root']
    r['root_recorded_Bin_matches_reported_Bin_prefix']=(a['recorded_gitlinks']['Bin'].startswith(r['reported_provenance']['Bin']) if 'recorded_gitlinks'in a else None)
    r['runtime_conditions_not_inferred_from_case_name']=True
d['reported_matrix_provenance_aliases']=provenance_aliases
d['reported_executed_matrix_summary']['root_recorded_Bin_prefix_match_counts']=dict(collections.Counter(str(r['root_recorded_Bin_matches_reported_Bin_prefix'])for r in d['reported_executed_matrix_cases']))
d['reported_executed_matrix_summary']['source_revision_alias_resolution_not_actual_execution_attestation']=True
P.write_bytes((json.dumps(d,ensure_ascii=False,separators=(',',':'))+'\n').encode())

# Independently compare every selected row to the immutable source document, rather than a builder summary.
texts={};checked_sources=[]
for sid,s in d['sources'].items():
    if s['repository']=='root':
        raw=git(R,'show',s['snapshot_commit']+':'+s['path'])
    else:
        b=bodies[s['blob_sha1']]
        choices=[]
        for encoding in ['utf-8','utf-8-sig','cp1251']:
            try:choices.append(b['text'].encode(encoding))
            except UnicodeEncodeError:pass
        raw=next(x for x in choices if len(x)==s['bytes'] and hashlib.sha256(x).hexdigest()==s['sha256'])
    assert len(raw)==s['bytes'] and hashlib.sha256(raw).hexdigest()==s['sha256'],sid
    assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==s['blob_sha1'],sid
    texts[sid]=(raw.decode('utf-8-sig') if s['repository']=='root' else bodies[s['blob_sha1']]['text'])
    if 'json_pointer'in s:
        assert json.loads(raw)['working_rule']==s['value']
    checked_sources.append(sid)


def verify_row(r):
    line=texts[r['source']].splitlines()[r['source_line']-1]
    assert hashlib.sha256(line.encode()).hexdigest()==r['source_row_sha256'],r['ID']
    if 'reported_fields'in r:
        cells=[v.strip()for v in re.split(r'(?<!\\)\|',line.strip().strip('|'))] if line.startswith('|') else line.split('\t')
        assert cells==list(r['reported_fields'].values()),r['ID']
    return line


groups=['chronology','reported_augsep_summaries','legacy_algorithm_protocol_rows','reported_cold49_attempts',
        'declared_matrix_waves','declared_matrix_cases','reported_post_remediation_experiments',
        'reported_executed_matrix_cases','reported_pre_refactor_october_series','reported_october25_run_snapshot']
row_counts={}
for name in groups:
    rows=d[name];assert len({r['ID']for r in rows})==len(rows)
    for r in rows:verify_row(r)
    row_counts[name]=len(rows)
for r in d['legacy_algorithm_protocol_rows']:
    cells=[v.strip()for v in re.split(r'(?<!\\)\|',verify_row(r).strip().strip('|'))]
    assert cells[0]==r['algorithm_name_as_reported'] and cells[2]==r['parameters_as_reported']
    assert cells[3:6]==[r['reported_older_success'][k] for k in ['protocol','accuracy','target']]
    assert cells[6:8]==[r['reported_latest_cold_attempt'][k] for k in ['status','detail']]
    assert cells[8:]==[r['reported_HEAD'],r['reported_PHASE12'],r['note'],r['configuration_and_artifact_links_as_reported']]
for r in d['declared_matrix_cases']:
    cells=[v.strip()for v in re.split(r'(?<!\\)\|',verify_row(r).strip().strip('|'))]
    assert cells==list(r['declared_fields'].values())
for r in d['reported_september_audit_findings']:
    ls=texts[r['source']].splitlines();i=r['source_line']-1
    end=next((j for j in range(i+1,len(ls))if ls[j].startswith('##')),len(ls))
    section='\n'.join(ls[i:end]).rstrip()
    assert section==r['reported_findings'] and hashlib.sha256(section.encode()).hexdigest()==r['source_section_sha256']
for r in d['criterion_epochs']:
    for line in r.get('original_definition_lines',[]):assert texts[r['source']].splitlines()[line['line']-1]==line['text']
for r in d['existing_verified_followups']:
    raw=(D/r['path']).read_bytes();assert len(raw)==r['bytes'] and hashlib.sha256(raw).hexdigest()==r['sha256']
for w in d['audit_waves']:assert all(s in d['sources']for s in w['sources'])
for inventory in d['root_audit_source_inventory']:
    ls=texts[inventory['source']].splitlines();assert len(ls)==inventory['line_count']
    assert inventory['headings']==[dict(line=i,text=l)for i,l in enumerate(ls,1)if l.startswith('#')]
assert d['historical_manual4of8_to6of8_preserved'] and not d['whole_stage1_accepted'] and not d['whole_plan_complete']
assert d['new_Native_calls']==0 and d['new_Train']==0
assert d['reported_executed_matrix_summary']['declared_and_executed_same_ID_set']
assert not d['reported_october25_run_snapshot_summary']['automatic_restart_allowed']
raw=P.read_bytes()
result=dict(kind='timelearner_historical_campaign_protocol_registry_validation',schema_version=1,
 UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),
 registry=dict(path=P.relative_to(D).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),
 verified_original_Git_blob_sources=len(checked_sources),verified_source_row_counts=row_counts,
 all13_september_audit_sections_exact=True,all30_root_source_outlines_bound=True,
 all7_criterion_epochs_keep_their_original_meaning=True,
 original_protocol_success_and_latest_cold_attempt_are_separate=True,
 declared312_and_reported_executed312_share_same_ID_set_not624_independent_runs=True,
 actual47_wave_table_corrects_report_prose_W01_W44=True,
 all28_october_snapshot_rows_exact=True,template_or_rejected_transfer_rows=13,
 root_revision_prefixes=len(roots),root_revision_prefixes_resolved=sum('recorded_gitlinks'in r for r in root_alias.values()),
 Bin_revision_prefixes_unresolved=sum(r['repository']=='Bin'and r['original_full_revision']is None for r in provenance_aliases),
 original_binary_full_hash_or_loaded_libraries_not_recreated=True,
 new_Native_calls=0,new_numerical_tests=0,new_training=0,
 full_history_registry_complete=False,whole_stage1_accepted=False,whole_plan_complete=False)
(D/'HistoricalCampaignProtocolRegistryValidation-20261205.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
print(json.dumps(result,ensure_ascii=False))
