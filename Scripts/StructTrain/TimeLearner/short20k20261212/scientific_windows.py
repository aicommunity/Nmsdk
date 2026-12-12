"""Account for the short cycle from closed report receipts, never from live DATA."""
import argparse
import hashlib
import json
from pathlib import Path

from search_evidence import require


def reconcile(folder):
    sources, rows = {}, {}

    def read(stem, optional=False):
        file = folder/('Short'+stem+'-20261212-a1.json')
        if optional and not file.exists():
            return None
        raw = file.read_bytes()
        sources[file.name] = hashlib.sha256(raw).hexdigest()
        return json.loads(raw.decode('utf-8-sig'))

    plan = read('ResearchCaseLedger')
    references = read('ReferenceReceipts')
    screen = {r['case_id']:r for r in references['cases']}
    historical = read('ScientificCheckpoint')['historical']
    branch = historical['branch_result']['value']
    classic = historical['classic_failure']['value']
    terminal = historical['historical_terminal']['value']
    require(terminal['f20000_exact_replay_not_available'] and terminal['source_unchanged']
            and not terminal['automatic_retry'] and terminal['Train_calls']==0
            and terminal['cases']==[branch] and branch['new_physical_windows']==8
            and branch['case_id']=='branch-rs-c250pf-480ms' and branch['frequency_hz']==2000
            and classic['execution']=='technical_incomplete' and not classic['automatic_retry']
            and classic['case_id']=='classic-rs-c250pf-480ms', 'historical source')
    require(len(screen)==len(references['cases'])==24, 'screen size')

    def add(key, stage, limit, status='awaiting_receipt', counted=None, **extra):
        require(key not in rows and (counted is None or 0 <= counted <= limit), key)
        rows[key] = dict(stage=stage, limit=limit, status=status, counted=counted,
                         upper_bound=limit if counted is None else counted, **extra)

    for spec in plan['cases']:
        key, limit, phase = spec['id'], spec['maximum_physical_windows'], spec['phase']
        if phase=='reference_screen':
            r = screen[key]
            groups = len(r['stages'])
            require(r['status']=='audited_metadata' and r['wall_seconds'] <= 1800
                    and r['reference_windows']==6*groups and 1<=groups<=4
                    and r['diagnostic_windows']==4 and r['physical_windows']==6*groups+4
                    and 0<=r['reused_windows']<=r['physical_windows']<=28, key)
            add(key, 'screen', limit, 'closed', r['physical_windows'], reused_included=r['reused_windows'],
                references=r['reference_windows'], singles=r['diagnostic_windows'])
        elif phase=='historical_recognition_replay':
            if spec['frequency_hz']==20000:
                add(key, 'history', limit, 'unavailable_clock', 0)
            elif spec['topology']=='classic':
                add(key, 'history', limit, 'technical_incomplete')
            else:
                add(key, 'history', limit, 'closed', branch['new_physical_windows'])
        elif phase=='conditional_training':
            top, variant = spec['topology'], spec['variant']
            stem = top.title()+variant.upper()
            train, cal = read(stem, True), read(stem+'Cal', True)
            cid = key.replace('-train-', '-cal-')
            if train is None:
                require(cal is None, 'orphan Cal')
                add(key, 'Train', limit)
            else:
                require(train['job']==key.replace('-train-', '-search-')+'-20261212-a1'
                        and train['status']=='closed' and train['archive_verified']
                        and screen[train['condition']]['four_references']
                        and train['initial_revision']==screen[train['condition']]['revision'], key)
                detail = train['training_detail']['sequence']
                partial = sum(g['windows'] for g in detail if not g['consumed'])
                count = sum(g['windows'] for g in detail)
                fresh = train['fresh_windows']
                require(count==train['training_windows']<=450 and fresh in (0,60)
                        and count+fresh==train['windows']==train['budget_charge'], 'Train windows')
                add(key, 'Train', limit, 'closed', count+fresh, train=count, fresh=fresh,
                    unconsumed_included=partial)
            if cal is None:
                add(cid, 'Cal', spec['maximum_Cal_windows'])
            else:
                require(cal['job']==cid+'-20261212-a1' and cal['source_revision']==train['final_revision']
                        and cal['windows'] in (17,34,51) and (not cal['Cal_passed'] or cal['windows']==51), cid)
                add(cid, 'Cal', spec['maximum_Cal_windows'], 'closed', cal['windows'],
                    threshold_accepted=cal['Cal_passed'])
        else:
            require(phase=='conditional_locked_evaluation', 'unknown stage')
            add(key, 'Test', limit)
    totals = {}
    for stage, maximum in [('history',32),('screen',672),('Train',3072),('Cal',306),('Test',1064),('all',5146)]:
        subset = [r for r in rows.values() if stage=='all' or r['stage']==stage]
        require(sum(r['limit'] for r in subset)==maximum, stage)
        totals[stage] = dict(maximum=maximum, counted=sum(r['counted'] or 0 for r in subset),
                             technical_reserve=sum(r['limit'] for r in subset if r['status']=='technical_incomplete'),
                             pending_reserve=sum(r['limit'] for r in subset if r['status']=='awaiting_receipt'),
                             upper_bound=sum(r['upper_bound'] for r in subset))
    require(totals['screen']['counted']==references['summary']['physical_windows']
            and sum(r.get('reused_included',0) for r in rows.values())==references['summary']['reused_included_once']
            and totals['all']['maximum']==plan['maximum_scientific_windows'] and len(rows)==44, 'ledger totals')
    return dict(scope='Closed receipts only. Pending includes unreviewed cases and conditional Test. '
                      'Null counts are unknown. Engineering excluded.', sources=sources, totals=totals, cases=rows)


if __name__=='__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('folder', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    ledger = reconcile(args.folder)
    with args.output.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(ledger, stream, indent=2, allow_nan=False)
        stream.write('\n')
    print(ledger['totals'])
