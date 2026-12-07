import collections
import csv
import datetime
import hashlib
import io
import json
import os
import re
import subprocess
import sys
from pathlib import Path

R = Path.cwd()
D = R / 'Docs/StructTrain/TimeLearner'
T = Path(os.environ['TEMP'])
REV = 'd33dff5f0e8c62dd5e521c11cf590af883de538a'
os.environ.update(GIT_NO_LAZY_FETCH='1', GIT_NO_REPLACE_OBJECTS='1', GIT_OPTIONAL_LOCKS='0')
sys.path.insert(0, str(R))
from Scripts.StructTrain.TimeLearner.history import resolve_revision


def git(*args, repo=R):
    return subprocess.check_output(['git', '--no-replace-objects', '-C', str(repo), *args])


def source(path, rev=REV, original=None):
    raw = git('show', rev + ':' + path)
    blob = git('rev-parse', rev + ':' + path).decode().strip()
    return dict(repository='root', snapshot_commit=rev, original_revision=original or rev,
                path=path, blob_sha1=blob, bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest(),
                publication_not_original_execution_capture=True), raw.decode('utf-8-sig')


def cols(line):
    return [v.strip() for v in re.split(r'(?<!\\)\|', line.strip().strip('|'))]


def tables(text):
    lines = text.splitlines()
    head = None
    for i, line in enumerate(lines):
        if line.startswith('|') and i + 1 < len(lines) and re.fullmatch(r'[| :\-]+', lines[i+1]):
            head = cols(line)
            continue
        if not line.startswith('|'):
            head = None
            continue
        if not head or re.fullmatch(r'[| :\-]+', line):
            continue
        cells = cols(line)
        assert len(cells) == len(head), (i + 1, cells, head)
        yield dict(source_line=i+1, source_row_sha256=hashlib.sha256(line.encode()).hexdigest(),
                   reported_fields=dict(zip(head, cells)))


registry = json.loads((D / 'HistoricalCampaignProtocolRegistry-20261205.json').read_bytes())
assert {'root25Oct', 'project_rules'} <= registry['sources'].keys()
bodies = json.loads((T / 'tl-root-historical-audit-bodies-20261205.json').read_bytes())
source_text = {}
root_inventory = []
for body in bodies:
    sid = 'root-audit-' + '/'.join(body['path'].split('/')[-2:])
    record, text = source(body['path'])
    assert body['blob'] == record['blob_sha1'] and body['sha256'] == record['sha256']
    registry['sources'][sid] = record
    source_text[sid] = text
    root_inventory.append(dict(source=sid, line_count=len(text.splitlines()),
                               headings=[dict(line=i, text=l) for i, l in enumerate(text.splitlines(), 1)
                                         if l.startswith('#')],
                               inventory_is_not_a_runtime_revalidation=True))


def sid(base, name):
    return 'root-audit-TimeLearner-2026-' + base + '-review/' + name


def findings(base, name, prefix):
    ID = sid(base, name)
    text = source_text[ID]
    lines = text.splitlines()
    result = []
    for i, line in enumerate(lines):
        if re.match(r'^### ' + re.escape(prefix) + r'\d+', line):
            end = next((j for j in range(i+1, len(lines)) if lines[j].startswith('##')), len(lines))
            section = '\n'.join(lines[i:end]).rstrip()
            result.append(dict(ID=re.search(re.escape(prefix)+r'\d+', line).group(), source=ID,
                               source_line=i+1, heading=line, source_section_sha256=hashlib.sha256(section.encode()).hexdigest(),
                               reported_findings=section, original_scheduler_or_runtime_coverage_not_promoted=True,
                               current_runtime_adjudication=None))
    return result


r_findings = findings('09-24', 'README.md', 'R')
tl_findings = findings('09-26', 'README.md', 'TL-')
assert len(r_findings) == 7 and len(tl_findings) == 6
registry['reported_september_audit_findings'] = r_findings + tl_findings
after = sid('09-24', 'EXPERIMENTS_AFTER_FIXES.ru.md')
after_rows = list(tables(source_text[after]))
registry['reported_post_remediation_experiments'] = [dict(ID='H-SEP24-POSTFIX-'+str(i+1).zfill(2), source=after,
    **row, evidence_level='historical_summary_of_run_bundles', new_runtime_verdict=None)
    for i, row in enumerate(r for r in after_rows if r['source_line'] in range(57,68))]
assert len(registry['reported_post_remediation_experiments']) == 11

# Resolve root source snapshots without manufacturing old refs or execution claims.
contexts = []
for original in ['23e4e8231e2bd1c7201f724fd5510f824c229dad',
                 '14286c9ebf80193a3436790850ba39e3844fbe44',
                 'e2c52d0271193dfc853bcab4da07a4cb813362b8',
                 'f28d08689939e3c9d8c28f35fd6bd63fb7948f16']:
    resolution = resolve_revision(R, original)
    links = {}
    for line in git('ls-tree', resolution['resolved_revision'], 'Bin', 'Libraries/Nmsdk-PulseLib', 'Rdk').decode().splitlines():
        meta, path = line.split('\t')
        links[path] = meta.split()[2]
    contexts.append(dict(**resolution, recorded_gitlinks=links, actual_original_runtime_heads=None))
registry['root_audit_reported_baseline_contexts'] = contexts

matrix_original = contexts[-1]['original_revision']
matrix_rev = contexts[-1]['resolved_revision']
matrix_path = 'Docs/Audit/TimeLearner-2026-09-26-review/evidence/metrics/TIMELEARNER_MATRIX_WAVES_20261010.md'
record, text = source(matrix_path, matrix_rev, matrix_original)
assert git('show', matrix_rev + ':' + matrix_path) == (T/'tl-executed312-source-20261205.md').read_bytes()
registry['sources']['root_executed312'] = record
matrix = [r for r in tables(text) if next(iter(r['reported_fields'].values())).startswith('W')]
assert len(matrix) == 312
executed = []
for row in matrix:
    fields = list(row['reported_fields'].values())
    provenance = dict(v.split('=', 1) for v in fields[-1].split('; '))
    executed.append(dict(ID=fields[0], source='root_executed312', **row,
                         reported_provenance=provenance, actual_original_binary_sha256=None,
                         current_native_training_certificate=None, original_raw_observations_recovered_by_this_review=False,
                         new_runtime_verdict=None))
assert len({r['ID'] for r in executed}) == 312
counts = {key:dict(collections.Counter(list(r['reported_fields'].values())[idx] for r in executed))
          for key, idx in [('training',1),('quality',2),('detection',3)]}
assert counts['training'] == dict(not_converged_at_stop=255, converged_need0=32,
                                 converged_posttune_finalized=9, cpp_training_refusal=16)
assert counts['quality'] == dict(not_evaluated_training_incomplete=271, evaluation_error=12, fail=25, **{'pass':4})
assert counts['detection'] == dict(not_evaluated_training_incomplete=271, evaluation_error=12, detected=15, target_not_detected=14)
planned = {r['ID'] for r in registry['declared_matrix_cases']}
executed_ids = {r['ID'] for r in executed}
registry['reported_executed_matrix_cases'] = executed
registry['reported_executed_matrix_summary'] = dict(counts=counts,
    distinct_wave_ids=sorted({r['ID'].split('_')[0] for r in executed}),
    actual_table_waves=47, rows=312,
    source_prose_qualification='The historical audit says W01-W44; the actual source table contains W01-W47. Preserve the312 row counts but do not copy the44-wave description.',
    declared_and_executed_same_ID_set=planned == executed_ids,
    executed_not_in_declaration=sorted(executed_ids-planned), declared_without_result=sorted(planned-executed_ids),
    independent_runs_not_double_counted=True,
    Console_sha256_prefix_counts=dict(collections.Counter(r['reported_provenance']['Console'] for r in executed)),
    full_binary_identity_not_reconstructed_from_prefix=True)

oct_source = sid('09-26', 'SYSTEMATIZATION_2026-10-25.md')
series = [r for r in tables(source_text[oct_source]) if 109 <= r['source_line'] <= 128]
assert len(series) == 20
registry['reported_pre_refactor_october_series'] = [dict(ID='H-OCT25-SERIES-'+str(i+1).zfill(2), source=oct_source,
    **row, evidence_level='historical_pre_refactor_summary', original_positive_margin_is_not_current_PASS=True,
    new_runtime_verdict=None) for i, row in enumerate(series)]
snap_path = 'Docs/Audit/TimeLearner-2026-09-26-review/SYSTEMATIZATION_2026-10-25_snapshot.tsv'
record, text = source(snap_path)
registry['sources']['root25Oct_snapshot'] = record
ls = text.splitlines()
header = ls[1].removeprefix('# ').split('\t')
snap = []
for line_num, line in enumerate(ls, 1):
    if not line or line.startswith('#'):
        continue
    cells = line.split('\t')
    assert len(cells) == len(header)
    f = dict(zip(header, cells))
    snap.append(dict(ID=f['host']+':'+f['job'], source='root25Oct_snapshot', source_line=line_num,
                     source_row_sha256=hashlib.sha256(line.encode()).hexdigest(), reported_fields=f,
                     trained_Test_reported=f['test_is_trained'] == 'True',
                     template_or_rejected_transfer_not_a_trained_Test=f['test_is_trained'] == 'False',
                     historical_status_not_a_current_live_process=True, new_runtime_verdict=None))
assert len(snap) == 28 and len({r['ID'] for r in snap}) == 28
registry['reported_october25_run_snapshot'] = snap
registry['reported_october25_run_snapshot_summary'] = dict(rows=len(snap),
    reported_trained_Test=sum(r['trained_Test_reported'] for r in snap),
    template_or_rejected_transfer=sum(r['template_or_rejected_transfer_not_a_trained_Test'] for r in snap),
    series_D_stopped_by_user=True, automatic_restart_allowed=False,
    reported_train_valid_does_not_override_series_binary_or_factor_defects=True)

registry['root_audit_source_inventory'] = root_inventory
registry['audit_waves'] = [
 dict(ID='H-AUDIT-SEP24', sources=[sid('09-24', n) for n in ['README.md','PLAN.ru.md','TAILS_EXEC.ru.md','AUDIT_RECONCILE_TAILS.ru.md','EXPERIMENTS_AFTER_FIXES.ru.md']],
      findings=['R'+str(i).zfill(2) for i in range(1,8)],
      interpretation='R01-R07 are measurement/calibration/provenance findings. Compiled extracted-function probes do not prove whole Rdk scheduling. Historical remediation retains scheduler not_observed and probe-only two-cycle limits. Gold control PASS is not a cold PASS; the declared six-clone cold subset is0/6.'),
 dict(ID='H-AUDIT-SEP26', sources=[sid('09-26','README.md'),sid('09-26','COLD_AUDIT_FIXES.plan.md')],
      findings=['TL-'+str(i).zfill(2) for i in range(1,7)],
      interpretation='The Classic epsilon type defect is reported fixed in source; it is not the proven cause of every historical failure. Branch NonSeparable is a valid quality outcome, not proof the entire learner is broken. Fourteen wave-C verifier FAILs include incomplete execution. Source/publication revisions differ.'),
 dict(ID='H-MATRIX-OCT10-13', sources=['root_executed312',sid('09-26','TIMELEARNER_FULL_MATRIX_BRANCH_AUDIT_2026-10-13.ru.md')],
      interpretation='Exactly312 source rows,47 actual wave IDs;41 reported completed trainings,271 refusal/incomplete;4 quality PASS,25FAIL,12evaluation_error among41. Historical Need0 is not a current measured convergence certificate. Prefix-only Console provenance remains incomplete.'),
 dict(ID='H-REAUDIT-OCT17', sources=[sid('09-26',n) for n in ['RE_AUDIT_CURRENT_STATE_2026-10-17.ru.md','DETECTION_GATE_HISTORICAL_AUDIT_2026-10-17.ru.md']],
      interpretation='Separate full same-matrix Test tuning from frozen inherited threshold; the strict audit-v2 gate changed after August. Need0, process completion and recognition quality are independent. Retained archive patches are not all absent patches and cannot be blanket imported or declared rejected.'),
 dict(ID='H-POSTP0-OCT18-20', sources=[sid('09-26',n) for n in ['ALGORITHM_UNDERSTANDING_AND_NEXT_PLAN_2026-10-18.ru.md','POST_P0_MATRIX_EXPAND_AND_NEXT_PLAN_2026-10-18.ru.md','POST_P0_SYNTHESIS_AND_NEXT_CYCLE_2026-10-19.ru.md','TIMELEARNER_AUDIT_AND_PLAN_2026-10-20.ru.md']],
      interpretation='Keep topology Classic/Branch separate from normalization N0/N1 and physical profile. Source fixes, completed training and a positive selectivity control are different evidence levels. Historical next-step proposals do not supersede the accepted current finite completion scope.'),
 dict(ID='H-PRE-REFACTOR-OCT23-25', sources=[oct_source,'root25Oct_snapshot'],
      interpretation='Twenty series and28 contemporaneous records retain the original margin, validity and stop annotations. A template Test after failed Train/export does not evaluate learned weights. Resync configured without actual intervention is not an intervention; one negative C-trim case is not a universal conclusion. SeriesD remains stopped.')]
registry['current_evidence_separation'] = dict(
    retired_historical_launchers='Stage09Accepted-20261205.json',
    current_parameter_contracts='CurrentPropertyLedger-20261205.json',
    current_mechanism_acceptance='FiniteAlgorithmLifecycleRemainder-20261203.json',
    last_specific_lifecycle_fix='LegacyLifecycleBoolAccepted-20261205.json',
    original32_findings_reconciled='Historical32DefectReconciliation-20261205.json',
    none_of_these_recreates_missing_original_run_capture=True,
    historical_nonseparable_or_incomplete_is_not_a_pending_defect_by_itself=True)
registry['counts'].update(september_audit_findings=13, post_remediation_rows=11, root_audit_markdown_sources=len(root_inventory),
    reported_executed_matrix_rows=312, reported_executed_matrix_waves=47, october_series=20, october_snapshot_rows=28)
registry['remaining'] = [
    'Join November/December archived scientific cohorts and final mode composition with source/observation availability and honest status.',
    'Final requirement-to-evidence review of historical code/parameter/evaluation record coverage; section indexing is not a fresh validation of all old claims.']
registry['UTC'] = datetime.datetime.now(datetime.timezone.utc).isoformat()
(D/'HistoricalCampaignProtocolRegistry-20261205.json').write_bytes((json.dumps(registry,ensure_ascii=False,separators=(',',':'))+'\n').encode())
print(json.dumps(dict(counts=registry['counts'], matrix=registry['reported_executed_matrix_summary'], snapshot=registry['reported_october25_run_snapshot_summary']), ensure_ascii=False))
