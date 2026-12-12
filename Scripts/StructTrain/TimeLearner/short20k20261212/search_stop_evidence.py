"""Join the actual graph at search termination to the independent physical window counts."""
import hashlib
import json
from pathlib import Path
import sys
from search_evidence import require


def collect(docs, work, stem):
    prefix = 'Short'+stem
    raw = (docs/(prefix+'-20261212-a1.json')).read_bytes()
    receipt = json.loads(raw)
    job = receipt['job']
    detail = receipt['training_detail']
    previous = json.loads((docs/(prefix+'Trajectory-20261212-a1.json')).read_bytes())
    proof = previous
    if 'search_stop_groups' not in proof:
        proof = json.loads((work/(job+'-trajectory-a3.json')).read_bytes())
    require(receipt['status']=='closed' and receipt['archive_verified'] and job==proof['job']==previous['job'],
            'case')
    for key in ('package_sha256','source','initial_revision','actual_revision','terminal','selected'):
        require(proof[key]==previous[key],key)
    require(detail['transcript_revision']==proof['transcript_revision']==proof['terminal']['search_terminal_revision']
            and detail['transcript_epoch']==proof['terminal']['search_terminal_epoch']
            and receipt['final_revision']==proof['actual_revision'], 'search or restored revision')
    groups = proof['search_stop_groups']
    require(0<len(groups)<=len(detail['sequence']), 'terminal groups')
    for g,r in zip(groups, detail['sequence'][-len(groups):], strict=True):
        require(g['input_index']+1==r['path'] and r['stage']=='search'
                and all(g[k]==r[k] for k in ('consumed','measured','windows')), 'terminal group')
    require(not groups[-1]['consumed'] and not groups[-1]['measured'], 'expected incomplete final group')
    return dict(job=job, receipt_sha256=hashlib.sha256(raw).hexdigest(),
                summary=proof['source'], package_sha256=proof['package_sha256'],
                search_epoch=detail['transcript_epoch'], search_revision=detail['transcript_revision'],
                search_parameters=proof['search_stop_parameters'], groups=groups,
                restored_epoch=detail['restored_epoch'], restored_revision=receipt['final_revision'],
                restored_parameters=proof['actual'], partial_candidate_residual=None)


if __name__=='__main__':
    docs,work,output,*stems=sys.argv[1:]
    require(stems and len(stems)==len(set(stems)), 'cases')
    results=[collect(Path(docs),Path(work),s) for s in stems]
    with Path(output).open('x',encoding='utf8',newline='\n') as f:
        json.dump(results,f,indent=2,allow_nan=False)
        f.write('\n')
    print([(r['job'],[p['length'] for p in r['search_parameters']]) for r in results])
