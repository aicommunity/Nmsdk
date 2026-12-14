"""Refresh only declared file identities; never change a control condition."""
from copy import deepcopy
import hashlib
import json

PROTOCOL='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/protocols/P5-local-m4-observer-control-v3.json'
OWN=['Scripts/StructTrain/AxoneTimeLearner/'+n for n in (
    'refresh_native_group_control_source.py','Run-Server15RefreshedM4Control.py')]


def need(value,reason):
    if not value:raise RuntimeError('refreshed_control_'+reason)


def refresh(recipe,blob):
    need(recipe.get('protocol_id')=='P5-local-m4-observer-control-v3' and
         recipe.get('kind')=='axone_local_m4_observer_control_contract','exact_control_recipe')
    names=[r['workspace_path']for r in recipe['source_records']]
    need(len(names)==len(set(names)) and PROTOCOL not in names,'nonrecursive_unique_records')
    result=deepcopy(recipe);records=[]
    for name in sorted(set(names)|set(OWN)):
        need(not name.startswith(('/', '\\')) and '..' not in name.split('/'),'relative_source_record')
        raw=blob(name).replace(b'\r\n',b'\n')
        records.append(dict(workspace_path=name,canonical_lf_bytes=len(raw),
                            canonical_lf_sha256=hashlib.sha256(raw).hexdigest()))
    result['source_records']=records
    need({k:v for k,v in result.items()if k!='source_records'}==
         {k:v for k,v in recipe.items()if k!='source_records'},'scientific_condition_unchanged')
    return result


def compiled_equivalence(changed,modules,original_modules):
    """The binary remains compiled from 3b; only Python/docs/Bin may differ."""
    need(modules==original_modules,'production_library_changed')
    for name in changed:
        need(name=='Bin' or name.endswith('.md') or name.startswith(('Docs/','Scripts/')),
             'compiled_source_changed:'+name)
        need(not name.lower().endswith(('.cpp','.h','.hpp','.c','.cc','.inc','.cmake')) and
             name.rsplit('/',1)[-1]!='CMakeLists.txt','compiled_source_changed:'+name)
    return dict(compiled_cpp_and_library_sources_unchanged=True,source_only_changes=list(changed))
