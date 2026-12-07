from pathlib import Path
from collections import Counter
import datetime,hashlib,json,re,subprocess
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner';p=D/'NovemberDecemberEvidenceRegistry-20261205.json';q=json.loads(p.read_bytes())
sources=q['sources'];keys=list(sources);payload=''.join(sources[n]['git_blob_sha1']+'\n'for n in keys).encode()
raw=subprocess.check_output(['git','-C',str(R),'cat-file','--batch'],input=payload);offset=0;bodies={}
for name in keys:
 end=raw.index(b'\n',offset);sha,kind,count=raw[offset:end].decode().split();size=int(count);offset=end+1;body=raw[offset:offset+size];offset+=size
 assert raw[offset:offset+1]==b'\n';offset+=1;r=sources[name]
 assert kind=='blob'and sha==r['git_blob_sha1']and size==r['bytes']and hashlib.sha256(body).hexdigest()==r['sha256']
 assert hashlib.sha1(b'blob '+str(size).encode()+b'\0'+body).hexdigest()==sha
 assert r['commit']==q['publication_snapshot']and r['path']=='Docs/StructTrain/TimeLearner/'+name
 assert subprocess.check_output(['git','-C',str(R),'rev-parse',r['commit']+':'+r['path']],text=True).strip()==sha
 assert (D/name).read_bytes().replace(b'\r\n',b'\n')==body
 bodies[name]=body.decode('utf8')
assert offset==len(raw)
selection=q['source_selection'];dated=sorted(p.name for p in D.glob('*.ru.md')if re.search(selection['dated_report_filename_regex'],p.name)and any(t in p.name for t in selection['dated_filename_any_token']))
assert len(dated)==194 and set(dated+selection['explicit_undated_reports'])=={r['source']for r in q['report_index']}
covered=set();table_rows=0
for t in q['reported_tables']:
 lines=bodies[t['source']].splitlines();i=t['line']-1;assert lines[i]==t['header']and lines[i+1]==t['separator']
 for j,row in enumerate(t['rows'],i+3):
  assert row['line']==j and row['text']==lines[j-1];identity=(t['source'],j);assert identity not in covered;covered.add(identity);table_rows+=1
 assert t['meaning']=='literal_reported_table_rows_not_independently_recounted_runs'
def at(x,pointer):
 for part in pointer.split('/')[1:]:
  k=part.replace('~1','/').replace('~0','~');x=x[int(k)]if isinstance(x,list)else x[k]
 return x
seen=set();groups=Counter()
for r in q['typed_result_records']:
 key=(r['source'],r['json_pointer']);assert key not in seen;seen.add(key);groups[r['group']]+=1
 original=at(json.loads(bodies[r['source']]),r['json_pointer']);assert original==r['source_claim']
 counts=original.get('counts',original.get('Test_counts',original.get('metrics',{}).get('pooled_counts')))
 if counts is None and isinstance(original.get('phases'),list):counts=next((v['counts']for v in original['phases']if v['phase']=='frozen-test'),None)
 criterion=r['reported_window_TP_TN_criterion']
 if criterion:assert criterion['passes']==(counts['TP']>=1 and counts['TN']>=2)
expected={'Nov-early-and-mid':15,'S-BASE12':12,'Nov-new-negatives':4,'S-PROFILES8':8,'S-INHIB20':20,'S-LEGACY8':8,'S-CRS':4,'S-CLOCK':2,'S-ADDITIONAL10':10,'S-CORRECTED2':2}
assert dict(groups)==expected
assert table_rows==1232 and len(q['reported_tables'])==215 and len(sources)==227 and len(q['typed_result_records'])==85
for r in q['dated_source_followup_adjudications']:assert r['earlier_source']in sources and r['later_source']in sources and r['does_not_change_original_measurement']
assert len(q['dated_source_followup_adjudications'])==14
assert q['new_Native_calls']==q['new_Train']==0 and q['aggregate_independent_Train_count']is None and q['aggregate_accuracy']is None and not q['whole_stage1_accepted']and not q['whole_plan_complete']
receipt=dict(kind='timelearner_november_december_registry_source_binding_validation',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),registry=dict(path=p.relative_to(R).as_posix(),bytes=p.stat().st_size,sha256=hashlib.sha256(p.read_bytes()).hexdigest()),publication_snapshot=q['publication_snapshot'],Git_blob_payloads_read=len(sources),all_Git_paths_bytes_sizes_SHA256_and_local_text_match=True,scientific_report_documents=202,dated_reports=194,explicit_undated_reports=8,literal_table_blocks=215,literal_table_data_rows=table_rows,all_rows_match_original_Git_source_lines=True,typed_JSON_pointer_bindings=85,all_original_JSON_payloads_unchanged=True,typed_group_counts=dict(groups),followup_links=14,counts_are_not_unique_independent_training_totals=True,original_runtime_commit_not_inferred_from_publication=True,all_source_primary_or_CSV_reaudited=False,new_Native_calls=0,new_Train=0,whole_stage1_accepted=False,whole_plan_complete=False)
(D/'NovemberDecemberEvidenceRegistryValidation-20261205.json').write_bytes((json.dumps(receipt,ensure_ascii=False,indent=2)+'\n').encode('utf8'))
print(json.dumps(receipt,ensure_ascii=False))
