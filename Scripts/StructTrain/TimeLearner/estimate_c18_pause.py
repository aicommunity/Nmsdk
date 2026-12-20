"""One a priori recovery interval from the C17R trained models. No sweep."""
import json
import math
from pathlib import Path
import sys


def estimate(d,a):
    # A transport estimate plus one exponential tail. This is a hypothesis,
    # not a bound for a nonlinear cascade. Units are 20 kHz clock ticks.
    def gap(m):
        return min(m['late_max']-m['threshold'],
                   m['threshold']-max(m['early_max'],m['foil_max'],m['stability']['low']))
    reserve=min(gap(d),gap(a))
    if not 0<reserve<1:raise ValueError('training margin')
    r=d['request']
    cable=math.ceil(5*(r['length']+1)*max(1,r['middle_scale'],r['distal_scale']))
    chain=max(a['request']['unit_links'])+40+7  # isolated input to first stem rise
    tail=math.ceil(math.log(reserve)/math.log(1-1/28.8))
    return dict(training_reserve=reserve,cable=cable,chain=chain,tail=tail,width=20,
                ticks=20+max(cable,chain)+tail)


def models(root):
    return [json.loads(json.loads((root/m/'training.json').read_bytes())['model'])
            for m in ['D-tip','A-joint']]


if __name__=='__main__':
    print(json.dumps(estimate(*models(Path(sys.argv[1]))),sort_keys=True))
