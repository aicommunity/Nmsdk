"""Protocol for the training-only choice of a native packet implementation."""
import json
from .packet_family_study import require, read, sha, write, sealed, setup

BINARY='5ed47e73b36efdf9384a16dda291f08aded6547a0583158f9555d3c4e59afc5c'
CASES={'C19':['D-policy'],'C17':['D-policy'],'C20':['D-policy','A-policy'],
       'C24':['D-policy'],'C25':['A-policy']}
SOURCES={('C17','D-policy'):'C17/D-full',('C20','D-policy'):'C20R/D-pair',
         ('C20','A-policy'):'C20R/A-edges',('C25','A-policy'):'C25R/A-coupled'}


def prediction(base,k,m):
    coverage=read(base/'C16R2/coverage.json')[k][m[0]]
    if m=='A-policy':
        collision=coverage['collision']
        p=read(base/(k+'R')/'prediction.json')
        if collision:return dict(p['A-edges'],policy_source=7)
        return dict(p['A-coupled'],policy_source=8)
    old=read(base/'D424/forecast.json')[k]
    if 'accepted' in old:return dict(old,policy_source=18)
    if 'error' in coverage:return dict(refused=coverage['error'])
    previous=base/SOURCES[k,m]
    model=json.loads(read(previous/'training.json')['model'])
    r=read(previous.parent/'prediction.json')[previous.name]
    require(old['refused'] in ('training gap','packet_fixed_geometry')
            and abs(coverage['threshold']-model['threshold'])<1e-12,'prior outcome')
    expected=[1,*coverage['settings'][:8]]
    failed=old.get('selected',9)
    edits=old['first']['edits']
    if failed==14:edits=1+old['layout'][3]
    elif failed==18:edits=sum(min(4,abs(v)) for v in old['placement'][2:])
    else:require(failed==9,'unsupported control')
    trial=dict(training=old.get('training',old['first']['training']),edits=edits)
    p=dict(r,policy_source=13,selected=coverage['stage'],steps=coverage['steps'],failed=failed,
           initial=old['first'],first=trial,settings=' '.join(map(str,expected)),
           accepted=str(coverage['threshold']))
    if p['selected']==12:
        fields=p['branch'].split()
        p['branch']=' '.join(['0',*fields[1:]])
    return p


def prepare(root):
    import shutil
    for k,methods in CASES.items():
        dest=root/k
        dest.mkdir()
        shutil.copytree(root.parent/k/'sealed',dest/'sealed')
        write(dest/'prediction.json',{m:prediction(root.parent,k,m) for m in methods})
        setup(dest,BINARY,methods)


def check_policy(m,proposal,ref,settings):
    source=proposal['policy_source']
    require(source==ref['policy_source'] and proposal['baseline']==19,'wrong policy')
    if m=='A-policy':
        require(source in (7,8) and (source==7)==bool(proposal.get('collision')),'wrong stem policy')
        return settings('A-route' if source==7 else 'A-coupled',dict(proposal,baseline=source),ref)
    require(source in (13,18) and proposal['separated'],'wrong branch policy')
    if source==18:return settings('D-displaced',dict(proposal,baseline=source),ref)
    x,y,j=map(float,ref['initial']['training'].split())
    trial=proposal['first_trial']
    require(y-x<=8.e-10 and abs(trial['high']-y)<1e-12 and abs(trial['low']-x)<1e-12
            and trial['limiter']==j and proposal['first_edits']==ref['initial']['edits']
            and proposal['failed_rule']==ref['failed'] and proposal['selected_baseline'] in (0,12),
            'incorrect structural rejection')
    return settings('D-staged',dict(proposal,baseline=source),ref)
