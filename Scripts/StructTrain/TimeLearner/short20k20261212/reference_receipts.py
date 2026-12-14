"""Reconcile screen controller reports, independent audits and process receipts only."""
import hashlib
import json
import sys
from pathlib import Path

FINGERPRINT = 'fab95a60809ddd096c729caa99a2bb625c8765fa028668b63e1f833f1660b39e'


def inventory(base):
    for topology in ('classic', 'branch'):
        for cap, spans in ((25, (25,50,100,200)), (1000, (25,200))):
            for duration in spans:
                for norm in ('ns', 'rs'):
                    ident = f'short20k-ref-{topology}-{norm}-c{cap}pf-d{duration}'
                    recovery = topology=='classic' and norm=='ns' and cap==25 and duration in (25,50)
                    batch = 1 if duration in (25,100) else 2
                    job = f'short20k-reference-screen-b{batch}-20261212-a{3 if recovery else 4}'
                    root = base/job/'cases'/ident
                    if not (root/'result.json').is_file():
                        yield dict(case_id=ident, status='no_closed_result', controller=job)
                        continue
                    hashes = {}

                    def read(p):
                        assert p.stat().st_size < 2*1024**2
                        data = p.read_bytes()
                        hashes[p.relative_to(base).as_posix()] = hashlib.sha256(data).hexdigest()
                        return json.loads(data)

                    r = read(root/'result.json')
                    assert r['case_id']==ident and r['frequency_hz']==20000
                    if r['validity']!='valid':
                        yield dict(case_id=ident, status='technical_incomplete', controller=job, sources=hashes)
                        continue
                    assert r['execution']=='completed' and r['initial_parameters_unchanged']
                    assert r['scientific_search_Train_calls']==r['search_physical_windows']==0
                    assert r['reference_capture_CLI_calls']==1 and 0 < r['wall_seconds'] <= 1800
                    original = job[:-1]+'1' if recovery else job
                    assert r['original_source_controller']==(original if recovery else None)
                    assert r['reused_physical_windows']==(25 if recovery else 0)
                    assert r['reused_physical_windows']+r['new_physical_windows']==r['physical_windows']<=28
                    groups = r['reference_groups']
                    assert 1<=len(groups)<=4 and len(groups)*6==r['reference_windows']
                    assert r['diagnostic_windows']==len(r['diagnostics'])==4
                    assert r['reference_windows']+4==r['physical_windows']
                    assert all(g['consumed'] for g in groups[:-1])
                    assert r['reference_complete'] is (len(groups)==4 and groups[-1]['consumed'])
                    assert r['reference_complete'] or not groups[-1]['consumed']
                    audit = read(root/'independent-references.json')['training_audit']
                    source = audit['source_audit']
                    composite = source['composite_measurements']
                    assert audit['package_digest_verified'] and source['package_digest_verified']
                    assert audit['model_epoch']==composite['source']['initial_epoch']==0
                    assert audit['model_revision']==composite['source']['initial_model_revision']==r['model_revision']
                    assert source['logical_groups']==len(groups) and source['native_probes']==r['reference_windows']
                    assert source['sampled_frames']==30001*r['reference_windows']
                    statuses = []
                    patterns = set()
                    for i,(g,a) in enumerate(zip(groups,composite['groups'],strict=True)):
                        request = g['logical_request']
                        assert g['group_id']==a['group_id'] and a['purpose']==g['purpose']=='reference'
                        assert a['input_index']==request['input_index']==i and request['model_epoch']==0
                        assert request['base_model_revision']==r['model_revision']
                        patterns.add(request['pattern_hash'])
                        assert g['complete_group'] and g['group_state']=='completed'
                        assert a['consumed']==g['consumed']==a['measured']==(a['geometry_validity']=='valid')
                        assert a['native_closure_recomputed'] and a['geometry_recomputed'] and a['selection_checked']
                        assert a['rejection_reason_recomputed'] and a['primary_traces_checked']==a['native_probes']==6
                        assert a['sampled_frames']==a['retained_frames']==180006
                        statuses.append(a['geometry_validity'])
                    assert len(patterns)==1
                    for i,d in enumerate(r['diagnostics']):
                        assert d['input_index']==0 and d['source_ordinal']==i and d['model_unchanged']
                        assert not d['training_started'] and d['execution']=='completed'
                        single = read(root/f'single-{i}-independent.json')
                        assert single['primary_evidence_checked'] and single['model_unchanged']
                        probe, = single['channel_diagnostics']['probes']
                        assert probe['complete'] and probe['samples']==30001 and probe['soma_values_match_primary']
                        assert probe['trial_id'].endswith('/'+ident+f'/single-{i}')
                    for phase in ('references','single-0','single-1','single-2','single-3'):
                        controller = original if phase in ('references','single-0') else job
                        proc = read(base/controller/'cases'/ident/(phase+'-process-closed.json'))
                        assert proc['all_processes_closed'] and proc['runtime_fingerprint']==FINGERPRINT
                        assert proc['runtime_provenance']=='loaded_files_captured'
                    yield dict(case_id=ident, controller=job, status='audited_metadata', topology=topology,
                               norm=norm, capacitance_pf=cap, duration_ms=duration,
                               revision=r['model_revision'], pattern_hash=patterns.pop(), stages=statuses,
                               four_references=r['reference_complete'], reason=r['reason'],
                               reference_windows=r['reference_windows'], diagnostic_windows=4,
                               physical_windows=r['physical_windows'], reused_windows=r['reused_physical_windows'],
                               wall_seconds=r['wall_seconds'], sources=hashes)


def summarize(rows):
    assert len(rows)==len({r['case_id'] for r in rows})==24
    audited = [r for r in rows if r['status']=='audited_metadata']
    pairs = []
    for a,b in zip(rows[::2],rows[1::2],strict=True):
        if a['status']==b['status']=='audited_metadata':
            pairs.append(dict(ns=a['case_id'], rs=b['case_id'], same_revision=a['revision']==b['revision'],
                              same_pattern=a['pattern_hash']==b['pattern_hash'], same_stages=a['stages']==b['stages']))
    return dict(audited=len(audited), four_references=sum(r['four_references'] for r in audited),
                revision_pattern_pairs=len(set((r['revision'],r['pattern_hash']) for r in audited)),
                reference_windows=sum(r['reference_windows'] for r in audited),
                diagnostic_windows=sum(r['diagnostic_windows'] for r in audited),
                physical_windows=sum(r['physical_windows'] for r in audited),
                reused_included_once=sum(r['reused_windows'] for r in audited),
                paired_norms=len(pairs), matching_pairs=sum(p['same_revision'] and p['same_pattern']
                    and p['same_stages'] for p in pairs)),pairs


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    rows = list(inventory(Path(sys.argv[1])))
    summary,pairs = summarize(rows)
    print(summary)
    with Path(sys.argv[2]).open('x',encoding='utf8') as stream:
        json.dump(dict(summary=summary, pairs=pairs, cases=rows,
                       scope='Closed case metadata. No fresh raw decode or independent replication inferred.'),
                  stream,indent=2,allow_nan=False)
