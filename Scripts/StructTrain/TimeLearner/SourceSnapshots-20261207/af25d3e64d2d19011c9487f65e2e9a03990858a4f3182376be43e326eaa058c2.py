from pathlib import Path
import os,sys,json,subprocess,hashlib,datetime,collections
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary').resolve();V=R/'Docs/StructTrain/TimeLearner';sys.path.insert(0,str(R))
from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
SNAPSHOT=subprocess.check_output(['git','-C',str(R),'rev-parse','HEAD'],text=True).strip()
repos={'root':R,'Bin':Path('E:/Science-Repo/nmsdk-bin-integrate-20261205')}
refs={}
def get(name):
 path='Docs/StructTrain/TimeLearner/'+name;raw=subprocess.check_output(['git','-C',str(R),'show',SNAPSHOT+':'+path]);refs[name]=dict(repository='root',commit=SNAPSHOT,path=path,blob=subprocess.check_output(['git','-C',str(R),'rev-parse',SNAPSHOT+':'+path],text=True).strip(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest());return json.loads(raw)if name.endswith('.json')else raw.decode('utf8')
h=get('HistoricalCampaignProtocolRegistry-20261205.json');n=get('NovemberDecemberEvidenceRegistry-20261205.json');defects=get('Historical32DefectReconciliation-20261205.json');properties=get('PropertyRequirementEvidenceAccepted-20261205.json');phasea=get('HistoricalPhaseAAlgorithmIdentity-20261205.json')
assert properties['total_effective_rows']==235 and properties['source_semantic_and_scoped_mechanism_binding_acceptance_complete']
assert phasea['confirmed_normalization']=='Rs'and not phasea['current_V2_implementation_or_measurement_equivalence_claimed']
assert len(h['sources'])==38 and len(n['sources'])==227 and len(defects['records'])==32
assert{d['ID']for d in defects['records']}=={'ERR-'+str(i).zfill(2)for i in range(1,33)}
assert all(d['current_treatment']and d['current_review']for d in defects['records'])and not defects['SeriesD_resumed']
allrecords=[dict(s,registry='AugOct',registry_key=k)for k,s in h['sources'].items()]+[dict(s,registry='NovDec',registry_key=k)for k,s in n['sources'].items()]
bodies={};checked=[];env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_TERMINAL_PROMPT':'0','GIT_OPTIONAL_LOCKS':'0'}
for repo,records in [(name,[r for r in allrecords if r['repository']==name])for name in repos]:
 request='\n'.join(r.get('snapshot_commit',r.get('commit'))+':'+r['path']for r in records)+'\n'
 proc=subprocess.run(['git','-C',str(repos[repo]),'cat-file','--batch'],input=request.encode(),capture_output=True,check=True,env=env,timeout=45)
 data=proc.stdout;pos=0
 for r in records:
  end=data.index(b'\n',pos);head=data[pos:end].decode().split();assert len(head)==3 and head[1]=='blob',(r,head)
  size=int(head[2]);raw=data[end+1:end+1+size];assert data[end+1+size:end+2+size]==b'\n';pos=end+2+size
  expected_blob=r.get('git_blob_sha1',r.get('blob_sha1',r.get('blob')))
  assert head[0]==expected_blob and size==r['bytes']and hashlib.sha256(raw).hexdigest()==r['sha256'],r['path']
  bodies[(r['registry'],r['registry_key'])]=raw.decode('utf-8-sig').splitlines();checked.append(dict(registry=r['registry'],source_key=r['registry_key'],repository=repo,commit=r.get('snapshot_commit',r.get('commit')),path=r['path'],blob=head[0],bytes=size,sha256=r['sha256']))
 assert pos==len(data)
assert len(checked)==265
source_rows=[]
for section,values in h.items():
 if not isinstance(values,list):continue
 for r in values:
  if not isinstance(r,dict)or not all(k in r for k in('source','source_line','source_row_sha256')):continue
  lines=bodies[('AugOct',r['source'])];line=lines[r['source_line']-1];assert hashlib.sha256(line.encode()).hexdigest()==r['source_row_sha256'],(section,r.get('ID'))
  source_rows.append(dict(section=section,ID=r.get('ID'),source=r['source'],line=r['source_line'],sha256=r['source_row_sha256']))
tables=[];total=0
for table in n['reported_tables']:
 lines=bodies[('NovDec',table['source'])];assert lines[table['line']-1]==table['header']and lines[table['line']]==table['separator']
 for row in table['rows']:assert lines[row['line']-1]==row['text']
 total+=len(table['rows']);tables.append(dict(source=table['source'],header_line=table['line'],rows=len(table['rows'])))
assert len(tables)==215 and total==1232
pointer_checks=[]
for row in n['typed_result_records']:
 value=json.loads('\n'.join(bodies[('NovDec',row['source'])]))
 for token in row['json_pointer'].split('/')[1:]:
  token=token.replace('~1','/').replace('~0','~');value=value[int(token)]if isinstance(value,list)else value[token]
 assert value==row['source_claim'],(row['source'],row['json_pointer'])
 pointer_checks.append(dict(source=row['source'],json_pointer=row['json_pointer'],role=row['role']))
assert len(pointer_checks)==85
publication_contexts=[]
for s in h['sources'].values():
 for ctx in s.get('root_publication_contexts',[]):
  raw=subprocess.check_output(['git','-C',str(R),'ls-tree',ctx['root'],*ctx['recorded_gitlinks']],env=env).decode()
  actual={line.split('\t',1)[1]:line.split('\t',1)[0].split()[2]for line in raw.splitlines()}
  assert actual==ctx['recorded_gitlinks'];publication_contexts.append(dict(root=ctx['root'],gitlinks=actual,original_runtime_HEAD_inferred=False))
assert len(publication_contexts)==4
hv=get('HistoricalCampaignProtocolRegistryValidation-20261205.json');assert hv['all7_criterion_epochs_keep_their_original_meaning']and hv['declared312_and_reported_executed312_share_same_ID_set_not624_independent_runs']and hv['actual47_wave_table_corrects_report_prose_W01_W44']
inv=get('HistoricalReportSourceInventory-20261205.json');assert inv['version_rows']==3575 and inv['missing_version_bodies']==0 and inv['all_source_body_SHA1_and_SHA256_verified']
for name in ['Historical32AndSourceInventoryValidation-20261205.json','HistoricalCompletedEvidenceRevalidation-20261107.json','HistoricalAugustReplay.ru.md','HistoricalAugustColdStart.ru.md','HistoricalProtocolCompletionVerification.json','HistoricalProtocolMatrixTemporalVerification.json','Stage09Accepted-20261205.json','CurrentPropertyLedger-20261205.json','FinalScientificMatrixCredit-20261205.json']:get(name)
result=dict(kind='timelearner_original_stage01_final_acceptance',schema_version=1,UTC=datetime.datetime.now(datetime.timezone.utc).isoformat(),source_root=SNAPSHOT,accepted_scope='Original stage1: evidence/mode/parameter/defect registry, preserving levels and unknowns. Not a new attestation of every historic run or acceptance of the whole plan.',property_rows_accepted=235,property_acceptance='PropertyRequirementEvidenceAccepted-20261205.json',historical_sources_verified=38,November_December_sources_verified=227,source_Git_blob_reverification=checked,exact_historical_source_rows_verified=source_rows,November_December_exact_report_tables=tables,November_December_report_table_rows=1232,exact_typed_result_pointer_checks=pointer_checks,publication_root_gitlinks_verified=publication_contexts,historical_criterion_epochs=7,historical_audit_waves=[a['ID']for a in h['audit_waves']],historical32_defects_reviewed=32,current_defect_treatments=dict(collections.Counter(d['current_treatment']for d in defects['records'])),old_fixed_claims_not_automatically_reopened=True,code_fix_not_automatically_runtime_verified=True,reported_experiment_rows_not_aggregated_as_independent_Train_count=True,actual_missing_original_runtime_knowledge_recreated=False,original_observations_and_error_statuses_preserved=True,three_August_comparison_levels_have_separate_evidence=['saved-state replay original protocol','native cold reconstruction and Train original protocol','frozen retained model with changed order and declared Dataset delay'],PhaseA_normalization_unknown_closed_by_original_source='HistoricalPhaseAAlgorithmIdentity-20261205.json',all_historical_source_claims_reclassified_as_runtime_verified=False,all_prior_experiments_successful=False,source_report_inventory_versions=3575,source_report_inventory_distinct_bodies=1599,source_report_inventory_unique_paths=2190,accepted_documents=list(refs.values()),stage1_accepted=True,whole_plan_complete=False,new_Native_calls=0,new_Train=0,new_scientific_measurement=False,SeriesD_resumed=False,remaining_outside_stage1=['Final current mathematical/mode/family documentation reconciliation and both DOCX scientific/GOST acceptance and external release.','Final requirement-by-requirement acceptance of original stages0-12 and published Git/runtime/artifact closure.'])
write_json_record(V/'Stage01Accepted-20261205.json',result,output_root=V.resolve())
print(json.dumps(dict(stage1_accepted=True,source_Git_blobs_verified=len(checked),historical_literal_rows=len(source_rows),NovDec_tables=len(tables),NovDec_table_rows=total,typed_result_pointers=len(pointer_checks),current_property_rows=235,whole_plan_complete=False)))
