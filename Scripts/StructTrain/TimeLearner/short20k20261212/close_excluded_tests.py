"""Close the ledger when the pre-Test decision excluded every model.

An admitted Test or technical source must be assessed separately; never count
either as an unused test allowance. This program only reads closed metadata.
"""
import argparse
import hashlib
import json
from pathlib import Path

from audit_selection import audit, CHANNELS, job
from scientific_windows import reconcile
from search_evidence import TOLERANCES, require


def reconcile_exclusions(ledger, decision):
    require(decision['scope']=='queue admission and exclusions only'
            and decision['latest_source_M40_closure_unix']<=decision['lock_unix']
            and not decision['admissions']
            and decision['choices']==[dict(topology=t,variant=None) for t in CHANNELS], 'admissions')
    tests = [job('test',top,v) for top in CHANNELS for v in TOLERANCES]
    require(decision['skipped']==tests, 'missing Test exclusion')
    rows = ledger['cases']
    require(all(r['status']=='closed' for r in rows.values() if r['stage'] in ('Train','Cal')),
            'missing Train/Cal')
    for top in CHANNELS:
        for v in TOLERANCES:
            name = 'short20k-cal-'+top+'-'+v.lower()
            require(rows[name]['threshold_accepted'] is False, 'unexpected Cal success')
        for label, variants in [('f',['F']), ('selected_f1_or_f5',['F1','F5'])]:
            name='short20k-test-'+top+'-'+label
            r=rows[name]
            require(r['stage']=='Test' and r['limit']==266 and r['counted'] is None, name)
            r.update(counted=0,upper_bound=0,status='not_admitted',
                     exclusions=[job('test',top,v) for v in variants])
    for key in ('Test','all'):
        total=ledger['totals'][key]
        require(total['pending_reserve']==4*266, 'unresolved cases')
        total.update(pending_reserve=0,upper_bound=total['counted']+total['technical_reserve'])
    total=ledger['totals']['all']
    require(total['counted']==sum(r['counted'] or 0 for r in rows.values())
            and total['technical_reserve']==8 and total['upper_bound']==sum(r['upper_bound'] for r in rows.values())
            and total['upper_bound']<=total['maximum']==5146, 'closure')
    ledger.update(scope='All finite cases accounted for. Historical Classic timeout unknown, charged up to 8. '
                        'Engineering excluded. Four Test allowances map to six mutually constrained job identifiers.',
                  lock_sha256=decision['lock_sha256'])
    return ledger


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    for arg in ('base','primary','replica','docs','decision','output'):
        parser.add_argument(arg,type=Path)
    args=parser.parse_args()
    saved=args.decision.read_bytes()
    receipt=audit(args.base,args.primary,args.replica,args.docs)
    require(json.loads(saved)==receipt, 'decision receipt differs from current witnesses')
    ledger=reconcile_exclusions(reconcile(args.docs),receipt)
    ledger['sources'][args.decision.name]=hashlib.sha256(saved).hexdigest()
    with args.output.open('x',encoding='utf8',newline='\n') as stream:
        json.dump(ledger,stream,indent=2,allow_nan=False)
        stream.write('\n')
    print(ledger['totals'])
