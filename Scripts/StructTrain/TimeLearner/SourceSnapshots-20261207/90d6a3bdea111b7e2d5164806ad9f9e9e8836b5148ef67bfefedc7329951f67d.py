from pathlib import Path
import datetime,json,os,re
T=Path(os.environ['TEMP']);R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary');D=R/'Docs/StructTrain/TimeLearner';p=D/'GoalProgress-20261130-RsCausal-Traversal.json';v=json.loads(p.read_bytes())
def got(name):
 r=json.loads((T/('tl-cycle-'+name+'-20261130.json')).read_bytes());assert r['rc']==0;return json.loads(r['stdout'])
v['UTC']=datetime.datetime.now(datetime.timezone.utc).isoformat();v['current_jobs']['Win8_matched_Rs_C_on_off']['latest_readback']=got('Win8-Rs-COn-r4-current');v['current_jobs']['Win8_matched_Rs_C_on_off'].pop('latest_readback_pending',None);j='branch-rs-capacitance-matched-cold-pair-jump12-20261130';q=json.loads((T/(j+'-controls')/'request.json').read_bytes());v['current_jobs']['Jump12_matched_Branch_Rs_C_on_off']=dict(request=q,deployment=got(j+'-dispatch'),latest_readback=got('Branch-Rs-COn-initial-current12'),protocol=json.loads((T/(j+'-controls')/'protocol.json').read_bytes()));v['completed_archives']['candidate_figures']=got('Rs-candidate-fourth-figures-current12');v['completed_archives']['candidate_causal_independent_reader']=got('candidate-causal-reader-current4');j='Win8-all33-temporal-report-independent-reader4-20261130';v['current_jobs']['Worker4_all33_temporal_report_reader']=dict(deployment=got(j+'-dispatch'),request=json.loads((T/(j+'-controls')/'request.json').read_bytes()),completion_not_yet_checked=True);v['fleet']=json.loads((T/'tl-fleet-Rs-cold-and-causal-published-20261130.json').read_bytes());v['fleet_limits']='Point-in-time snapshot. The later Jump12 Branch/Rs Train and Worker4 report reader are bound separately in current_jobs.'
v['pending']=['Full audits, actual conversion and recognition for newly declared cold pairs.','Short continuous stream outcomes and matched reset controls.','Full manual Soma/LT visual QA; eight selected original-pair LT views were reviewed.','Independent all33 temporal report restore and metadata/link checks.','All original requirements of stages1-12; only stage0 formally accepted.'];p.write_text(json.dumps(v,ensure_ascii=False,indent=2,allow_nan=False)+chr(10),'utf8')
changed=['ClassicRsFourthResetResults-20261130.ru.md','RsSearchBudgetAndColdFollowup-20261130.ru.md','CurrentStatus-20261130.ru.md','README.md','CapacitanceModeAdmission-20261130.ru.md','ElderClassicRsSavedPairRecognition-20261130.ru.md','ImplementationStatus.ru.md'];bad=[]
for name in changed:
 path=D/name
 for href in re.findall(r'\]\(([^)]+)\)',path.read_text('utf8')):
  if re.match(r'[a-zA-Z]+:|#|/',href):continue
  target=href.split('#')[0]
  if target and not(path.parent/target).exists():bad.append((name,href))
assert not bad,bad
assert len(v['fourth_reset_results'])==2 and all(x['terminal.json']['execution']=='completed'for x in v['fourth_reset_results'].values());assert v['goal_complete']is False and v['accepted_stages']==[0];assert all(v['current_jobs'][key]['latest_readback'].get('tests',{}).get('successful',False)for key in ['Win8_matched_Rs_C_on_off']);assert v['current_jobs']['Jump12_matched_Branch_Rs_C_on_off']['latest_readback']['cold_start']['exact_effective_graph_and_parameters_preserved']
print(json.dumps(dict(metadata_bytes=p.stat().st_size,checked_markdown_files=len(changed),broken_links=bad,current_job_groups=len(v['current_jobs']),new_heavy_artifacts_in_root_Git=False)))
