"""Publishable projection of a completed 260-parent binding; no model execution."""
import argparse
from collections import Counter
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import re
import socket
import subprocess

BASE='Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
PROTOCOL=BASE+'protocols/P6-main-axone-evaluation-v3.json'
INDEX=BASE+'P6/main-axone-evaluation-index.json'
REQUEST=BASE+'P6/main-all-parent-binding-v1/request.json'
ADMISSION_SOURCE=BASE+'protocols/P6-main-axone-evaluation-admission-v5.json'
BOUND_ADMISSION=BASE+'protocols/P6-main-bound-admission-v1.json'
SCRIPTS='Scripts/StructTrain/AxoneTimeLearner/'
EXTRA=[SCRIPTS+n for n in ('Run-Server15MainEvaluationMatrix.py','Run-Server15MainEvaluationBatch.py',
    'main_evaluation_matrix.py','main_evaluation_shutdown.py','test_main_evaluation_shutdown.py',
    'Prepare-Server15BoundMainP6.py','native_input_bundle.py','main_evaluation_input_contract.py',
    'test_main_evaluation_input_contract.py','main_evaluation_first_execution.py','test_main_evaluation_first_execution.py')]
GIT=r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'


def need(value,reason):
    if not value:raise RuntimeError('bound_p6_release_'+reason)


def read(path):return json.loads(Path(path).read_bytes())
def sha(raw):return hashlib.sha256(raw).hexdigest()
def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


def prepare(objects,commit,binding,output):
    need(socket.gethostname().upper()=='AQUA3060'and re.fullmatch('[0-9a-f]{40}',commit),'server_and_source')
    control=Path(r'C:\Projects\nmsdk-axone-control').resolve(strict=True)
    objects=objects.resolve(strict=True);binding=binding.resolve(strict=True);output=output.resolve()
    need(binding.is_relative_to(control)and output.is_relative_to(control)and not output.exists(),'fresh_control_namespace')
    state=read(binding/'result.json');job=state.get('binding_owned_job',{})
    need(state.get('finished')is True and state.get('complete')is True and state.get('models_executed')is False and
        job.get('execution')=='completed'and job.get('validity')=='valid'and job.get('returncode')==0 and
        job.get('all_processes_closed')is True and job.get('descendants_terminated')is False,'completed_real_binding_required')
    result=read(binding/'binding-result.json');request=read(binding/'request.json')
    need(result.get('bound_conditions')==260 and result.get('unbound_conditions')==0 and
        result.get('generated_files')==262 and result.get('models_executed')is False,'full_binding_scope')
    need(request.get('root_commit')==state['root_commit']and request.get('direct_parent_count')==248 and
        request.get('physical_reconstruction_parent_count')==10 and request.get('retained_payload_parent_count')==2,
        'preserved_parent_provenance')
    def git(repo,*args,payload=None):
        return subprocess.check_output([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],
            input=payload,creationflags=0x08000000)
    modules={name:git(objects,'ls-tree',commit,name).decode().split()[2]for name in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')}
    admission=json.loads(git(objects/'Bin','show',modules['Bin']+':'+ADMISSION_SOURCE[len('Bin/'):]))
    need(admission.get('kind')=='axone_main_evaluation_admission_v5_contract'and
        admission.get('protocol_id')=='P6-main-axone-evaluation-admission-v10'and
        len(admission.get('expected_test_ids',[]))==25,'full_25_case_admission_template')
    admission_names={r['workspace_path']for r in admission['source_records']}
    need(PROTOCOL not in admission_names and BOUND_ADMISSION not in admission_names,'acyclic_admission_records')
    physical_changes=git(objects,'diff','--name-only',state['root_commit'],commit,'--','Tests','Libraries','Rdk').strip()
    need(not physical_changes,'cpp_and_library_sources_unchanged')
    generated=binding/'generated';index=read(generated/INDEX);old=read(generated/PROTOCOL)
    need(index['all_conditions_bound']is True and len(index['bound_condition_ids'])==260 and
        not index['unbound_condition_ids']and old['maximum_native_workers']==10 and old['group_execution_allowed']is True,
        'actual_all_parent_group_configuration')
    paths={INDEX,PROTOCOL,*[row['workspace_path']for row in index['configurations'].values()]}
    need(len(paths)==262 and all(name.startswith(BASE)and '..'not in name.split('/')for name in paths),'generated_inventory')
    actual={p.relative_to(generated).as_posix()for p in generated.rglob('*')if p.is_file()}
    need(actual==paths,'unlisted_generated_file')
    counts=Counter()
    for selected,row in index['configurations'].items():
        value=read(generated/row['workspace_path'])
        need(value['id']==selected and value['runtime_execution_allowed']is True and
            value['binding_source_commit']==state['root_commit'],'configuration_identity')
        counts[value['training_binding'].get('provenance_kind','direct_training_v1')]+=1
    need(counts==dict(direct_training_v1=248,physical_reconstruction_v1=10,retained_training_payload_v1=2),
        'all_three_provenance_kinds')
    projected={name:(generated/name).read_bytes().replace(b'\r\n',b'\n')for name in paths if name!=PROTOCOL}
    projected[REQUEST]=encoded(request)
    names={r['workspace_path']for r in old['source_records']}|set(EXTRA)|{REQUEST,BOUND_ADMISSION,
        BASE+'P6/first-execution-after-0e7b1271-v1/registration.json'}
    need(PROTOCOL not in names and all(not n.startswith(('/', '\\'))and '..'not in n.split('/')for n in names),
        'nonrecursive_relative_source_records')
    contents=dict(projected);groups={}
    for name in sorted((names|admission_names)-set(contents)-{BOUND_ADMISSION}):
        repo,head,relative=objects,commit,name
        for prefix,revision in modules.items():
            if name.startswith(prefix+'/'):repo,head,relative=objects/prefix,revision,name[len(prefix)+1:];break
        groups.setdefault((repo,head),[]).append((name,relative))
    for (repo,head),entries in groups.items():
        raw=git(repo,'cat-file','--batch',payload=''.join(head+':'+relative+'\n'for _,relative in entries).encode());offset=0
        for name,relative in entries:
            end=raw.index(b'\n',offset);header=raw[offset:end].split()
            need(len(header)==3 and header[1]==b'blob','published_source_blob_missing:'+name)
            size=int(header[2]);payload=raw[end+1:end+1+size];offset=end+size+2
            need(len(payload)==size and raw[offset-1:offset]==b'\n','source_batch_truncated')
            contents[name]=payload.replace(b'\r\n',b'\n')
    fresh_admission=deepcopy(admission)
    fresh_admission['source_records']=[dict(workspace_path=name,canonical_lf_bytes=len(contents[name]),
        canonical_lf_sha256=sha(contents[name]))for name in sorted(admission_names)]
    need({k:v for k,v in fresh_admission.items()if k!='source_records'}==
        {k:v for k,v in admission.items()if k!='source_records'},'admission_tests_and_criteria_unchanged')
    projected[BOUND_ADMISSION]=encoded(fresh_admission);contents[BOUND_ADMISSION]=projected[BOUND_ADMISSION]
    new=deepcopy(old)
    new['source_records']=[dict(workspace_path=name,canonical_lf_bytes=len(contents[name]),
        canonical_lf_sha256=sha(contents[name]))for name in sorted(names)]
    need({k:v for k,v in new.items()if k!='source_records'}=={k:v for k,v in old.items()if k!='source_records'},
        'scientific_protocol_unchanged')
    projected[PROTOCOL]=encoded(new)
    need(all(0<len(raw)<=1024**2 for raw in projected.values()),'git_file_limit')
    output.mkdir(parents=True)
    for name,raw in projected.items():
        path=output/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
    return dict(kind='axone_bound_main_p6_source_release',schema_version=1,complete=True,source_root_commit=commit,
        binding_source_root_commit=state['root_commit'],models_executed=False,training_repeated=False,
        bound_conditions=260,parent_provenance_counts=dict(counts),files=len(projected),
        scientific_protocol_unchanged=True,cpp_and_library_sources_unchanged=True,
        source_records=len(new['source_records']),files_manifest=[dict(workspace_path=n,bytes=len(raw),sha256=sha(raw))
            for n,raw in sorted(projected.items())])


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('objects-root','binding-directory','output'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--root-commit',required=True);a=p.parse_args()
    value=prepare(a.objects_root,a.root_commit,a.binding_directory,a.output)
    (a.output/'release-result.json').write_bytes(encoded(value));print(json.dumps({k:v for k,v in value.items()if k!='files_manifest'}))


if __name__=='__main__':main()
