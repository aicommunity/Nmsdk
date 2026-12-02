"""Publish all fifty P6 local evaluations and five parent inputs before execution."""
from __future__ import annotations
import argparse
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import socket
import subprocess

GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
BRANCH='work/axone_timelearner/93-local-evaluation-lineage-recovery'
MODE='ten-native-one-reader-v1'
PROFILE='local-evaluation-ten-native-1GiB-v1'
CONTROL_POINTER=r'E:\Nmsdk-AxoneTimeLearner-Data\Seals\native-group-control-039cc70e-analysis-01\pointer.archive.json'
BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
RUNTIME=BASE+'P6/all-spans-local-m4-evaluation-v5/'
INDEX=RUNTIME+'conditions.json'
PROTOCOL=BASE+'protocols/P6-all-spans-local-m4-evaluation-v5.json'
MODULES=('Bin','Libraries/Nmsdk-PulseLib','Rdk')


def need(value,reason):
    if not value:raise ValueError(reason)


def read(path):return json.loads(Path(path).read_bytes())
def sha(raw):return hashlib.sha256(raw).hexdigest()
def record(raw):return {'bytes':len(raw),'sha256':sha(raw)}


def write_new(path,value):
    raw=(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()
    with Path(path).open('xb') as stream:stream.write(raw)


def member(name):
    need(isinstance(name,str) and name and '\\' not in name and ':' not in name and
        not PurePosixPath(name).is_absolute() and '..' not in PurePosixPath(name).parts,'publication_member')
    need(str(PurePosixPath(name))==name,'publication_noncanonical_member')
    return name


def revision(value):
    need(isinstance(value,str) and re.fullmatch('[0-9a-f]{40}',value),'publication_revision')
    return value


def git(repo,*args,payload=None):
    env=dict(os.environ,GIT_CONFIG_COUNT='2',GIT_CONFIG_KEY_0='gc.auto',GIT_CONFIG_VALUE_0='0',
        GIT_CONFIG_KEY_1='maintenance.auto',GIT_CONFIG_VALUE_1='false',GIT_TERMINAL_PROMPT='0',GCM_INTERACTIVE='Never')
    p=subprocess.run([GIT,'-C',str(repo),*args],input=payload,capture_output=True,env=env)
    need(p.returncode==0,'publication_git:'+p.stderr.decode(errors='replace')[-1500:])
    return p.stdout


def head(repo,root,name):return git(repo,'ls-tree',root,'--',name).decode().split()[2]


def expected_names(index):
    need(index.get('kind')=='axone_all_spans_local_m4_evaluation_index' and
        index.get('protocol_id')=='P6-all-spans-local-m4-evaluation-v5' and
        index.get('runtime_execution_allowed') is True,'publication_bound_index')
    configs=index['configurations']
    ids={f'span{span}_{state}_{method}' for span in (25,50,100,200,480) for state in ('uniform','hetero')
        for method in ('managed','teacher_plastic','teacher_frozen','activity_plastic','activity_frozen')}
    need(type(configs) is dict and set(configs)==ids and len(index['bound_condition_ids'])==50 and
        set(index['bound_condition_ids'])==ids,'publication_fifty_conditions')
    inputs=index['training_inputs_records']
    need(type(inputs) is dict and set(inputs)=={'25','50','100','200','480'},'publication_five_training_inputs')
    names={INDEX,PROTOCOL}
    for key,value in configs.items():
        name=member(value['workspace_path']);need(name==RUNTIME+key+'.json','publication_configuration_path');names.add(name)
    for span,value in inputs.items():
        name=member(value['workspace_path']);need(name==RUNTIME+'inputs/span'+span+'.json','publication_training_inputs_path');names.add(name)
    need(len(names)==57,'publication_fifty_seven_files')
    return names

def check_changes(root_names,bin_names,expected):
    names={n[len('Bin/'):] for n in expected}
    inputs={(RUNTIME+'inputs/span'+str(span)+'.json')[len('Bin/'):] for span in (25,50,100,200,480)}
    # Rebinding the same five P5 parents preserves these input bytes. Every one
    # of the 57 blobs is still read and checked against the request below.
    need(set(bin_names)<=names and names-set(bin_names)<=inputs,'publication_bin_changes')
    need('Bin' in root_names and all(n=='Bin' or
        (member(n).startswith('Docs/StructTrain/AxoneTimeLearner/') and n.endswith(('.md','.json'))) for n in root_names),
        'publication_code_changed')


def group_configuration(value,root,case_id):
    need(value.get('kind')=='axone_all_spans_local_m4_evaluation_condition' and value.get('id')==case_id and
        value.get('runtime_execution_allowed') is True and value.get('binding_source_commit')==root and
        type(value.get('binding_version')) is int and value['binding_version']==3 and
        value.get('group_resource_profile')==PROFILE and
        type(value.get('execution_limits',{}).get('maximum_memory_bytes')) is int and
        value['execution_limits']['maximum_memory_bytes']==1024**3,'group_publication_explicit_memory_profile')
    admitted=value.get('group_control_admission',{})
    pointer=admitted.get('control_pointer',{})
    control_root=admitted.get('control_root_commit')
    need(type(control_root) is str and re.fullmatch('[0-9a-f]{40}',control_root),
         'group_publication_actual_control_binding')
    expected_pointer=str(Path(r'E:\Nmsdk-AxoneTimeLearner-Data')/'Seals'/
        ('native-group-control-'+control_root[:8]+'-analysis-01')/'pointer.archive.json')
    need(admitted.get('kind')=='axone_main_group_control_admission' and admitted.get('current_root_commit')==root and
        type(admitted.get('workers')) is int and admitted['workers']==10 and
        type(admitted.get('windows')) is int and admitted['windows']==99 and
        admitted.get('models_executed_by_verifier') is False and pointer.get('path')==expected_pointer and
        type(pointer.get('bytes')) is int and pointer['bytes']>0 and
        type(pointer.get('sha256')) is str and re.fullmatch('[0-9a-f]{64}',pointer['sha256']),
        'group_publication_actual_control_binding')


def publication_mode(value):
    need(value.get('execution_mode')==MODE and type(value.get('native_workers')) is int and value['native_workers']==10 and
        type(value.get('reader_parallelism')) is int and value['reader_parallelism']==1,'group_publication_execution_mode')


def prepare(source,root,generated,output):
    root=revision(root)
    need(git(source,'rev-parse','HEAD').decode().strip()==root and
        not git(source,'status','--porcelain','--untracked-files=all').strip(),'publication_clean_authoring')
    index=read(generated/INDEX);names=expected_names(index)
    actual={p.relative_to(generated).as_posix() for p in generated.rglob('*') if p.is_file()}
    need(actual==names,'publication_generated_scope')
    records={}
    for name in sorted(names):
        path=generated/name;need(not path.is_symlink() and not path.is_junction(),'publication_generated_reparse')
        raw=path.read_bytes();need(len(raw)<=1024**2 and b'\r' not in raw,'publication_generated_format')
        records[name]=record(raw)
    for key,item in index['configurations'].items():
        name=item['workspace_path'];value=read(generated/name)
        need(item['canonical_lf_bytes']==records[name]['bytes'] and item['canonical_lf_sha256']==records[name]['sha256'],
            'publication_index_digest')
        need(value.get('runtime_execution_allowed') is True and value.get('binding_source_commit')==root,
            'publication_binding_root')
        group_configuration(value,root,key)
        need(value['training_inputs_record']==index['training_inputs_records'][str(value['span_ms'])],
            'publication_condition_training_inputs_disagree')
    for span,item in index['training_inputs_records'].items():
        name=item['workspace_path'];value=read(generated/name)
        need(item['canonical_lf_bytes']==records[name]['bytes'] and item['canonical_lf_sha256']==records[name]['sha256'],
            'publication_training_inputs_digest')
        need(value.get('kind')=='axone_all_spans_local_m4_evaluation_inputs' and value.get('schema_version')==1 and
            value.get('span_ms')==int(span) and value.get('parent_analysis_complete') is True and
            len(value.get('cases',[]))==10 and {r['id'] for r in value['cases']}==
            {key for key in index['configurations'] if key.startswith('span'+span+'_')},
            'publication_training_inputs_scope')
    recipe=read(generated/PROTOCOL)
    prefix='P6AllSpansLocalM4/AxoneLocalM4Evaluation.ImportsCalibratesAndEvaluatesEveryDeclaredOutcome/'
    need(recipe.get('kind')=='axone_all_spans_local_m4_evaluation_contract' and
        recipe.get('protocol_id')=='P6-all-spans-local-m4-evaluation-v5' and
        recipe.get('runtime_execution_allowed') is True and len(recipe['expected_test_ids'])==50 and
        set(recipe['expected_test_ids'])=={prefix+key for key in index['configurations']},'publication_protocol_scope')
    for item in recipe['source_records']:
        name=member(item['workspace_path']);path=generated/name if name in names else source/name
        raw=path.read_bytes().replace(b'\r\n',b'\n')
        need(len(raw)==item['canonical_lf_bytes'] and sha(raw)==item['canonical_lf_sha256'],'publication_recipe_source:'+name)
    value={'kind':'axone_local_evaluation_group_publication_request','schema_version':1,'branch':BRANCH,'control_root_commit':root,
        'execution_mode':MODE,'native_workers':10,'reader_parallelism':1,
        'verifier_sha256':sha(Path(__file__).read_bytes()),'generated_files':records,
        'module_commits':{name:head(source,root,name) for name in MODULES},
        'models_executed':False,'publication_required_before_build':True}
    write_new(output,value)
    return value


def verify(objects,request_path,publication_path,expected_request_sha,output):
    need(sha(request_path.read_bytes())==expected_request_sha,'publication_request_changed')
    request=read(request_path);publication=read(publication_path)
    need(request['kind']=='axone_local_evaluation_group_publication_request' and request['schema_version']==1 and
        request['branch']==BRANCH and request['verifier_sha256']==sha(Path(__file__).read_bytes()),'publication_request_contract')
    publication_mode(request);publication_mode(publication)
    control=revision(request['control_root_commit']);execution=revision(publication['execution_root_commit'])
    need(publication.get('kind')=='axone_local_evaluation_group_publication' and publication.get('schema_version')==1 and
        publication.get('control_root_commit')==control and publication.get('branch')==BRANCH and
        publication.get('request_sha256')==expected_request_sha,'publication_response_contract')
    git(objects,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
    git(objects,'merge-base','--is-ancestor',control,execution)
    git(objects,'merge-base','--is-ancestor',execution,'origin/'+BRANCH)
    modules={name:head(objects,execution,name) for name in MODULES}
    for name in MODULES:
        git(objects/name,'fetch','--quiet','--no-recurse-submodules','origin',BRANCH)
        git(objects/name,'merge-base','--is-ancestor',modules[name],'origin/'+BRANCH)
        need(head(objects,control,name)==request['module_commits'][name],'publication_control_gitlink')
        if name!='Bin':need(modules[name]==request['module_commits'][name],'publication_library_changed')
    git(objects/'Bin','merge-base','--is-ancestor',request['module_commits']['Bin'],modules['Bin'])
    names=set(request['generated_files']);index=json.loads(git(objects/'Bin','show',modules['Bin']+':'+INDEX[4:]))
    need(names==expected_names(index),'publication_request_files')
    root_names=git(objects,'diff','--name-only',control,execution,'--').decode().splitlines()
    bin_names=git(objects/'Bin','diff','--name-only',request['module_commits']['Bin'],modules['Bin'],'--').decode().splitlines()
    check_changes(root_names,bin_names,names)
    for name,expected in request['generated_files'].items():
        raw=git(objects/'Bin','show',modules['Bin']+':'+member(name)[4:])
        need(record(raw)==expected,'publication_blob_changed:'+name)
        if name in {r['workspace_path'] for r in index['configurations'].values()}:group_configuration(json.loads(raw),control,Path(name).stem)
    value={'kind':'axone_local_evaluation_group_verified_publication','schema_version':1,'analysis_complete':True,
        'execution_mode':MODE,'native_workers':10,'reader_parallelism':1,
        'control_root_commit':control,'execution_root_commit':execution,'branch':BRANCH,'module_commits':modules,
        'request_sha256':expected_request_sha,'publication_record':record(publication_path.read_bytes()),
        'generated_files_verified':57,'code_unchanged':True,'models_executed':False}
    write_new(output,value);return value


def main():
    p=argparse.ArgumentParser(description=__doc__);commands=p.add_subparsers(dest='action',required=True)
    q=commands.add_parser('prepare')
    for name in ('source-root','generated-root','output'):q.add_argument('--'+name,type=Path,required=True)
    q.add_argument('--root-commit',required=True)
    q=commands.add_parser('verify')
    for name in ('objects-root','request','publication','output'):q.add_argument('--'+name,type=Path,required=True)
    q.add_argument('--request-sha256',required=True)
    a=p.parse_args();need(socket.gethostname().upper()=='AQUA3060','publication_server15_only')
    if a.action=='prepare':value=prepare(a.source_root,a.root_commit,a.generated_root,a.output)
    else:value=verify(a.objects_root,a.request,a.publication,a.request_sha256,a.output)
    print(json.dumps({k:v for k,v in value.items() if k not in ('generated_files','module_commits')},ensure_ascii=False))


if __name__=='__main__':main()
