"""Reconstruct C28 using the frozen C28 protocol and the shared native reader."""
from pathlib import Path
import json
import sys
from . import allocate_c28
from .compare_c25 import compare_trial
from .whole_cost import fields
from .prospective_reserve import contrast
from .packet_family_study import require, read


def compare(root,tmp):
    return compare_stage(root,tmp,allocate_c28,'C28','C27')


def compare_stage(root,tmp,protocol,name,previous):
    q=compare_trial(root,tmp,protocol,name,previous)
    variants=q['results']
    for m,r in variants.items():
        fit=read(root/m/'training.json')
        saved=r.get('model') or fit['evidence']
        r['complexity']=fields(m,saved)
        if m=='D-staged' and saved:
            r['complexity']['projection_steps']=saved['projection_steps']
            require(r['complexity']['mode']==read(root/'prediction.json')[m]['selected'],'wrong stage')
        if m in ('D-policy','A-policy') and saved:
            source=saved['policy_source']
            pred=read(root/'prediction.json')[m]
            require(source==pred['policy_source'],'wrong policy source')
            r['complexity']['policy_source']=source
            if m=='D-policy':
                require(saved['selected_baseline']==pred['selected'],'wrong decision')
                if source==13:r['complexity']['projection_steps']=saved['projection_steps']
        if 'guard' in r:
            # refineBranch also evaluates the pair on a plain unextended
            # branch, even if it leaves the resistance unchanged.
            stage=saved.get('selected_baseline') if m in ('D-staged','D-policy') else None
            plain=(m=='D-full' or stage==0) and not saved.get('paired_contacts') and not saved['request'].get('tip')
            r['guard']['training_pair']=bool(stage==12 or plain)
    pairs=[('D-S','A-S'),('D-RC','A-RC'),('D-full','A-full')]
    pairs.append(('D-policy','A-policy') if 'D-policy' in variants else ('D-staged','A-coupled'))
    if 'D-eighths' in variants:
        pairs.append(('D-eighths','A-policy'))
    if 'D-capacity' in variants:
        pairs.append(('D-capacity','A-policy'))
    if 'D-fixed' in variants:
        pairs.append(('D-fixed','A-coupled'))
    if 'D-displaced' in variants:
        pairs.append(('D-displaced','A-coupled'))
    q['distances']={d+' vs '+a:contrast(root,[m if variants[m]['admitted'] else None for m in (d,a)])
                    for d,a in pairs}
    return q


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
