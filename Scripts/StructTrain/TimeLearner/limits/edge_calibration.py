"""One extra boundary example on an open panel, without changing the learner.

No grid, simulator output or model is read to choose the extra example.
The allocation file here is for disclosed L09 targets only.
"""
import argparse
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from TimeLearner.limits.independent import read, write, require, expected
from TimeLearner.limits.labelled_reader import design
from TimeLearner.limits.protocol import MIN_ISI, ACCEPT, REJECT, TOLERANT, NO, YES, classify


def boundary_example(target):
    a,b,c,d = target
    # A shift of the third pulse by the rejection radius can cross the
    # minimum separation. Project onto that edge by moving its predecessor.
    if c - b < MIN_ISI + REJECT:
        x = (a, c-REJECT-MIN_ISI, c-REJECT, d)
        if x[1] >= a+MIN_ISI:
            return x
    # With a short terminal interval, test a dense terminal triplet.
    if d-c < MIN_ISI+REJECT:
        x = (a, d-2*MIN_ISI, d-MIN_ISI, d)
        if classify(target,x,TOLERANT)[1] == NO:
            return x
    return None


def augment(source, include_corner=False):
    for name,(spec,arm,ref) in source.items():
        require(name==spec['name']+arm and name==ref['name'],'case mismatch')
        if arm[1]!='T':
            continue
        extra = boundary_example(spec['target'])
        if not extra:
            continue
        rows,_ = design(expected(spec,arm))
        if any(tuple(r['ticks'])==extra for r in rows):
            continue
        require(classify(spec['target'],extra,TOLERANT)[1] == NO,'not a rejection')
        spec['cal']['T'].append(list(extra))
        updated,_ = design(expected(spec,arm))
        require(updated[:-1]==rows and updated[-1]['role']=='calibration'
                and updated[-1]['label']==NO,'training changed')
        # Clipping the upper-right acceptance corner removes a positive
        # example in the standard panel if the last interval is short.
        a,b,c,d = spec['target']
        if include_corner and c+ACCEPT>d-MIN_ISI:
            corner = [a,b+ACCEPT,d-MIN_ISI,d]
            if (corner[2]-corner[1]>=MIN_ISI and
                    not any(r['ticks']==corner for r in updated)):
                require(classify(spec['target'],corner,TOLERANT)[1]==YES,'not a positive example')
                spec['cal']['T'].append(corner)
                final,_ = design(expected(spec,arm))
                require(final[:-1]==updated and final[-1]['role']=='calibration'
                        and final[-1]['label']==YES,'unexpected positive calibration')
        yield name, (spec,arm,ref)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('source',type=Path)
    parser.add_argument('dest',type=Path)
    parser.add_argument('--include-corner',action='store_true')
    args = parser.parse_args()
    require(not args.dest.exists(),'new file required')
    batch = dict(augment(read(args.source),args.include_corner))
    write(args.dest,batch)
    for name,(spec,_,_) in batch.items():
        print(name,spec['cal']['T'][-1])
