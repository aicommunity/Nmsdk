"""Regenerate the current P8 contract chain without changing its experiments."""
import argparse
import ast
from copy import deepcopy
import hashlib
import importlib.util
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import socket
import subprocess
import sys
import traceback

ROOT = Path(r'C:\Projects\nmsdk-axone-timelearner')
CONTROL = Path(r'C:\Projects\nmsdk-axone-control')
GIT = r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe'
SCRIPTS = 'Scripts/StructTrain/AxoneTimeLearner/'
BASE = 'Bin/Configs/SpikeSamples/StructTrain/AxoneTimeLearner/'
PROTOCOLS = BASE+'protocols/'
COUNTS = {'P8-prepared-arbor-attachment-v5.json':15,'P8-arbor-foundations-v7.json':106,
          'P8-single-receiver-arbor-binding-v1.json':8,'P8-trained-arbor-transfer-admission-v1.json':5,
          'P8-trained-arbor-growth-admission-v4.json':6,'P8-trained-arbor-growth-foundations-v2.json':120}
GENERATORS = ['generate_arbor_readout_contract.py','generate_shared_delay_transaction_contract.py',
              'generate_arbor_attachment_contract.py','trained_arbor_transfer.py','trained_arbor_growth.py']


def need(value, reason):
    if not value:raise ValueError('P8_closure_'+reason)


def sha(raw):return hashlib.sha256(raw).hexdigest()


def git(repo, *args, payload=None):
    value = subprocess.run([GIT,'-c','gc.auto=0','-c','maintenance.auto=false','-C',str(repo),*args],
                           input=payload,capture_output=True,timeout=120)
    need(value.returncode == 0,value.stderr.decode(errors='replace')[-2500:])
    return value.stdout


def member(root, name):
    need(type(name) is str and name == PurePosixPath(name).as_posix() and
         not name.startswith('/') and '\\' not in name and ':' not in name and
         all(p not in ('','..','.') for p in name.split('/')), 'relative_source_path')
    path = root/name
    need(path.resolve().is_relative_to(root.resolve()), 'source_member_scope')
    return path


def load(name, path):
    spec = importlib.util.spec_from_file_location(name,path);module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module);return module


def same_method(before, after):
    need({k:v for k,v in before.items() if k != 'source_records'} ==
         {k:v for k,v in after.items() if k != 'source_records'}, 'experiment_or_native_roster_changed')
    need([r['workspace_path'] for r in before['source_records']] ==
         [r['workspace_path'] for r in after['source_records']], 'declared_source_inventory_changed')


def mismatch(root, value):
    bad = []
    for row in value['source_records']:
        raw = member(root,row['workspace_path']).read_bytes().replace(b'\r\n',b'\n')
        if len(raw) != row['canonical_lf_bytes'] or sha(raw) != row['canonical_lf_sha256']:
            bad.append(row['workspace_path'])
    return bad


def snapshot(root):return {p.relative_to(root).as_posix():sha(p.read_bytes()) for p in root.rglob('*') if p.is_file()}


def generate(source, folder, originals):
    working = folder/'workspace';shutil.copytree(source,working)
    sys.path[:0] = [str(working),str(working/SCRIPTS)]
    generated = {}
    attachment = load('P8_closure_attachment_'+folder.name,working/SCRIPTS/GENERATORS[2])
    raw = attachment.generate(working,folder/'attachment')
    for name,payload in zip((attachment.OUTPUT,attachment.FOUNDATIONS_OUTPUT),raw,strict=True):
        generated[name] = payload;member(working,name).write_bytes(payload)
    transfer = load('P8_closure_transfer_'+folder.name,working/SCRIPTS/'trained_arbor_transfer.py')
    growth = load('P8_closure_growth_'+folder.name,working/SCRIPTS/'trained_arbor_growth.py')
    for label,producer,prefix in [('transfer',transfer,transfer.SOURCE),('growth',growth,growth.SOURCE)]:
        rows = producer.generate(working,folder/label)
        designs = {n:b for n,b in rows.items() if n.startswith(prefix)}
        need(len(rows) == 53 and len(designs) == 51 and
             all(member(source,n).read_bytes() == b for n,b in designs.items()), 'all_102_condition_files_unchanged')
        for name,payload in rows.items():
            if name.startswith(PROTOCOLS):generated[name] = payload;member(working,name).write_bytes(payload)
    need(set(generated) == {PROTOCOLS+n for n in COUNTS}, 'exact_six_contracts')
    gate = load('P8_closure_gate_'+folder.name,working/SCRIPTS/'Run-Server15NativeGate.py')
    for name,payload in generated.items():
        value = json.loads(payload);same_method(originals[name],value)
        need(len(value['expected_test_ids']) == COUNTS[name[len(PROTOCOLS):]] and
             gate.declared_tests(value,'','all') == value['expected_test_ids'], 'unchanged_actual_native_roster')
        need(mismatch(working,value) == [], 'final_contract_dependency_mismatch')
    return generated,working


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root-commit',required=True);p.add_argument('--output',type=Path,required=True);a = p.parse_args()
    sys.dont_write_bytecode = True
    need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060' and
         re.fullmatch('[0-9a-f]{40}',a.root_commit), 'server15_and_exact_root')
    out = a.output.resolve();need(out.parent == CONTROL and not out.exists(), 'fresh_control_output');out.mkdir()
    result = dict(kind='axone_trained_arbor_runtime_source_preparation',schema_version=1,
        analysis_complete=False,root_commit=a.root_commit,producer_sha256=sha(Path(__file__).read_bytes()),
        models_executed=False,cpp_compiled=False,actual_native_cases_completed=0,
        scientific_matrix_complete=False,actual_P5_readback_repeated=False,runtime_conditions_bound=0)
    try:
        modules = {m:git(ROOT,'ls-tree',a.root_commit,m).decode().split()[2] for m in ('Bin','Libraries/Nmsdk-PulseLib','Rdk')}
        originals = {PROTOCOLS+n:json.loads(git(ROOT/'Bin','show',modules['Bin']+':'+(PROTOCOLS+n)[4:])) for n in COUNTS}
        names = {r['workspace_path'] for v in originals.values() for r in v['source_records']}
        names |= set(originals) | {SCRIPTS+n for n in GENERATORS} | {SCRIPTS+Path(__file__).name}
        source = out/'source';source.mkdir();groups = {};records = []
        for name in sorted(names):
            member(source,name)
            module = next((m for m in modules if name.startswith(m+'/')), '')
            groups.setdefault(module,[]).append((name,name[len(module)+1:] if module else name))
        for module,rows in groups.items():
            head = modules[module] if module else a.root_commit
            data = git(ROOT/module,'cat-file','--batch',payload=''.join(head+':'+n+'\n' for _,n in rows).encode());offset = 0
            for name,_ in rows:
                end = data.index(b'\n',offset);header = data[offset:end].split()
                need(len(header) == 3 and header[1] == b'blob', 'source_blob_missing:'+name)
                size = int(header[2]);raw = data[end+1:end+1+size];offset = end+size+2
                need(len(raw) == size and data[offset-1:offset] == b'\n', 'source_blob_truncated')
                path = member(source,name);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
                if name.endswith('.py'):ast.parse(raw,filename=name)
                records.append(dict(workspace_path=name,commit=head,bytes=len(raw),sha256=sha(raw)))
            need(offset == len(data), 'source_batch_has_extra_bytes')
        need((source/SCRIPTS/Path(__file__).name).read_bytes() == Path(__file__).read_bytes(), 'published_producer')
        before = snapshot(source)
        result['original_mismatches'] = {name:mismatch(source,value) for name,value in originals.items()}
        first,working = generate(source,out/'pass1',originals)
        second,_ = generate(source,out/'pass2',originals)
        need(first == second, 'generation_not_bytewise_repeatable')
        # A refresh cannot silently alter a test, resource bound or scientific scope.
        base = json.loads(first[PROTOCOLS+'P8-arbor-foundations-v7.json']);rejected = []
        for label,change in [('drop_test',lambda v:v['expected_test_ids'].pop()),
                ('reorder_tests',lambda v:v['expected_test_ids'].reverse()),
                ('wall_limit',lambda v:v.update(maximum_wall_seconds=v['maximum_wall_seconds']+1)),
                ('runtime_flag',lambda v:v.update(runtime_execution_allowed=False)),
                ('kind',lambda v:v.update(kind='other'))]:
            altered = deepcopy(base);change(altered)
            try:same_method(base,altered)
            except ValueError:rejected.append(label)
            else:raise ValueError('P8_closure_mutation_was_accepted:'+label)
        altered = deepcopy(base);altered['source_records'][0]['canonical_lf_sha256'] = '0'*64
        need(mismatch(working,altered), 'corrupt_source_digest_was_accepted');rejected.append('source_digest')
        output = out/'generated';output.mkdir()
        for name,raw in first.items():
            path = member(output,name);path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(raw)
        need(snapshot(source) == before, 'immutable_export_changed')
        compiled = ['Tests/Integration','Libraries/Nmsdk-PulseLib','Rdk','CMakeLists.txt','CMakePresets.json']
        need(git(ROOT,'diff','--name-only','21921099f1e7f21f12438e590cbdce8992a6c857',a.root_commit,'--',*compiled) == b'',
             'compiled_model_profile_changed_since_accepted_P5_source_readback')
        result.update(analysis_complete=True,module_commits=modules,source_records=records,
            source_files=len(records),python_AST_files=sum(r['workspace_path'].endswith('.py') for r in records),
            contracts=[dict(workspace_path=n,bytes=len(b),sha256=sha(b),native_cases=COUNTS[n[len(PROTOCOLS):]]) for n,b in first.items()],
            all_six_contracts_have_current_dependency_bytes=True,only_source_records_changed=True,
            transfer_condition_files_unchanged=51,growth_condition_files_unchanged=51,
            semantic_mutations_rejected=rejected,compiled_profile_equal_to_prior_accepted_source=True)
    except Exception:result['error'] = traceback.format_exc()
    (out/'result.json').write_text(json.dumps(result,indent=2,allow_nan=False)+'\n',encoding='utf-8')
    print(json.dumps({k:result.get(k) for k in ('analysis_complete','source_files','error')}))
    return 0 if result['analysis_complete'] else 1


if __name__ == '__main__':raise SystemExit(main())
