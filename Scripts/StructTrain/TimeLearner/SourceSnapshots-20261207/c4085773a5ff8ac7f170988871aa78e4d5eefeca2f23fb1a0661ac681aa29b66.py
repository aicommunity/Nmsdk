from pathlib import Path
import json,subprocess,hashlib,os
R=Path('E:/Science-Repo/nmsdk-probe-budget-boundary')
D=R/'Docs/StructTrain/TimeLearner'
S='adf4fa7a9f14d59b1a223b45dab825690ece449f'
paths=['Scripts/audit-probes/generate_probes.py',
 'Scripts/audit-probes/review-20260924/generate_analyzer_probe.py',
 'Docs/Audit/TimeLearner-2026-09-24-review/evidence/analyzer/analyzer-historical.cpp',
 'Docs/Audit/TimeLearner-2026-09-24-review/evidence/analyzer/analyzer-current.cpp']
def git(*a):return subprocess.check_output(['git','-C',str(R),*a],stderr=subprocess.PIPE)
manifest=json.loads((D/'script_migration.json').read_bytes())
assert len(manifest['retired_files'])==456 and len(manifest['moved_files'])==7
rows=[]
for path in paths:
    raw=git('show',S+':'+path)
    working=(R/path).read_bytes()
    assert working==raw or working.replace(b'\r\n',b'\n')==raw, 'non-line-ending source changes:'+path
    subprocess.run(['git','-C',str(R),'diff','--quiet','--',path],check=True)
    entry=dict(repository='root',old_path=path,action='retired_historical',archive_commit=S,
       last_change_commit=git('log','-1','--format=%H',S,'--',path).decode().strip(),
       blob_sha1=git('rev-parse',S+':'+path).decode().strip(),content_sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),
       archive_url='https://github.com/aicommunity/Nmsdk/blob/'+S+'/'+path,
       retrieval_command=['git','show',S+':'+path],replacement=None,
       reason='Historical method-extraction Analyzer/Delay fixture with scalar Rdk adapters; not a current scheduler/lifecycle/Train→Test integration. Direct PostTune and GUI production tests remain in the standalone target without extracted sources.',
       original_results='preserved; archive_commit is a retrieval snapshot, not an experiment execution-source claim',
       source_hash_scope='exact Git blob bytes; Windows checkout line endings may be CRLF')
    rows.append(entry)
for path in paths:
    target=(R/path).resolve(strict=True)
    assert target.is_relative_to(R.resolve()) and target.is_file() and not target.is_symlink()
    target.unlink()
manifest['retired_files'].extend(rows)
manifest['scope']+='; four remaining historical Analyzer method-extraction sources retired (two generators and two generated standalone C++ programs); direct production PostTune and GUI targets preserved without generated extraction. Final runtime/global inventory/CLI closure remains unproven.'
assert manifest['complete'] is False
(D/'script_migration.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n','utf8')
report=dict(kind='timelearner_final_four_extracted_analyzer_sources',schema_version=1,
 source_root=S,records=rows,record_count=467,retired_records=460,moved_records=7,
 unchanged_production_components=True,unchanged_counterexamples_cpp=True,
 remaining_CMake_targets=['audit_existing_gui','audit_counterexamples'],
 removed_CMake_dependency='Python interpreter, configure-time generated extracted_probes.cpp',
 historical_measurements_preserved=True,server_acceptance_pending=True,whole_stage9_complete=False)
(D/'FinalExtractedAnalyzerRetirement-20261205.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n','utf8')
(Path(os.environ['TEMP'])/'tl-final4-analyzer-migration-records-20261205.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2),'utf8')
print('retired4 exact archived sources; manifest467 (460 retired,7 moved), complete=false')
