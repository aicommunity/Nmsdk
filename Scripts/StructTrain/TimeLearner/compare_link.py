"""A280. Compare one physical link with simultaneous arrivals in existing matched projects."""
from pathlib import Path
import json
import sys
from .compare_packet_families import native
from .compare_c18 import axon
from .compare_c16r import changed
from .packet_family_study import require, sealed


def compare(root,tools):
    output={}
    for task,alias,candidate in [('C16','C16R','A-sync'),('C22','C22','A-route')]:
        left,right=root/task,root/alias
        c,design,_=sealed(left)
        d,_,_=sealed(right)
        require(c==d,'different assignment')
        before,rows=native(left,'A-S')
        after,other=native(right,candidate)
        x,y=before['request'],after['request']
        require(x['unit_links'][1]==y['unit_links'][1]+1 and
                all(x['unit_links'][j]==y['unit_links'][j] for j in (0,2,3)) and
                all(x[k]==y[k] for k in ('gain','turn_on','synapse_ohms','center')),
                'not a one-link comparison')
        def summarize(folder,method,model,signals):
            axon(folder,tools,method,model,signals,design)
            return dict(length=model['request']['unit_links'][1],target=model['onsets'],
                        training_gap=model['training_gap'],fp=model['fp_inputs'],
                        free_gap=model['threshold_gap'],threshold=model['threshold'],
                        positive=model['target_percent'],negative=model['minimum_percent'],
                        strongest=model['free_negative_input'])
        output[task]=dict(structural=summarize(left,"A-S",before,rows),synchronous=summarize(right,candidate,after,other),
                          changes=changed(rows,other))
    return output


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
