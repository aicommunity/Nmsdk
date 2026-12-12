"""Bounded reading of a sealed pair. Byte coverage and diagnostic contrasts stay distinct."""
import p8_train_closure as closure
import p8_window_coverage as coverage
import p8_paired_train as pairs
from p8_sealed_window_diagnostic import need,read_json


def review(archives,span,mode,node,raw,files,ref,pin=None):
    need(mode in ('teacher','activity') and span in (25,50,100,200,480),'scope')
    initial='hetero' if mode=='teacher' else 'uniform'
    config=[read_json(b) for b in files]
    declaration=pairs.declarations(span,initial,mode,raw,config,ref)
    need([a.root.name for a in archives]==declaration['attempts'],'sealed_order')
    result=dict(declaration=declaration,runs=[],classification_evaluated=False,
                convergence_assessed=False,whole_pair_accepted=False,automatic_retry=False)
    for a,b in zip(archives,files,strict=True):
        need(a.raw('inputs/runtime-case.json')==b,'original_bytes')
        row=closure.closed_run(a,mode,node,pin)
        result['runs'].append(row)
        row['coverage']=coverage.audit(a)
        a.verify_after()
    # Do not silently substitute the last file for a predeclared ordinal.
    # An unreadable selected record invalidates the contrast, not the closure evidence.
    expected=[]
    for run in result['runs']:
        states=[]
        train=run['coverage']['phases']['Train']
        for i in pairs.POINTS:
            if i>=train['maximum']:raise ValueError('ordinal_out_of_bounds')
            state,=[s for lo,hi,s in train['ranges_inclusive'] if lo<=i<=hi]
            states.append('read' if state=='byte_verified' else state)
            if state=='rejected' or (i==0 and state!='byte_verified'):
                result.update(contrast_status='withheld_train_integrity_or_empty')
                return result
        expected.append(states)
    measured=pairs.read_pair(archives,span,initial,mode,raw,files,ref)
    result.update(measured,contrast_status='diagnostic_only')
    need([[q['state'] for q in series] for series in result['observations']]==expected,'ordinal_coverage')
    return result
