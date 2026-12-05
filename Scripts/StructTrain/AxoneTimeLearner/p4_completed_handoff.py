"""Read a completed P4 publication and its real 260 Train/26 group archives.

No launch, fetch, output, reservation or independent P6 acceptance is performed.
Pure inventory checks are components only; readback requires actual sealed data.
"""
import json
import os
from pathlib import Path
import subprocess
from types import SimpleNamespace

import main_evaluation_lineage as h
import main_group_matrix_publication as pub
import main_canonical_phase as phase
import run_main_matrix_batch as batch
from main_capacity import record
from Scripts.StructTrain.AxoneTimeLearner import main_native_group_state as groups

CONTROL_ROOT = '5c1638dd29560b806a1d551e2d5d38e741169d99'
SDKS = Path(r'C:\Projects\nmsdk-axone-sdks')
FILES = ('state.json', 'progress.json', 'launch.json', 'binding-publication-request.json',
         'publication.json', 'verified-publication.json')


def need(value, reason):
    if not value:
        raise ValueError('P7_completed_P4_'+reason)


def git(repo, *args):
    env = dict(os.environ, GIT_NO_LAZY_FETCH='1', GIT_OPTIONAL_LOCKS='0', GIT_TERMINAL_PROMPT='0')
    value = subprocess.run([pub.GIT, '-c', 'gc.auto=0', '-C', str(repo), *args],
                           capture_output=True, timeout=60, env=env)
    need(value.returncode == 0, 'cached_git:'+value.stderr.decode(errors='replace')[-1000:])
    return value.stdout


def terminal(state, progress, owner_alive):
    need(owner_alive is False and state.get('finished') is True and state.get('complete') is True and
         state.get('training_matrix_complete') is True and not state.get('error') and
         state.get('root_commit') == progress.get('control_root_commit') == CONTROL_ROOT and
         progress.get('phase') == 'training_matrix_closed_independent_evaluation_pending',
         'closed_controller_required')


def inventory(value, root):
    need(value.get('kind') == 'axone_main_group_matrix_dispatch' and
         type(value.get('schema_version')) is int and value['schema_version'] == 1 and
         value.get('root_commit') == root and value.get('finished') is True and
         value.get('analysis_complete') is True and value.get('training_matrix_complete') is True and
         value.get('classification_evaluated') is False and value.get('scientific_matrix_complete') is False and
         not value.get('error'), 'closed_training_matrix_scope')
    cases, native = value.get('cases'), value.get('native_groups')
    need(type(cases) is list and len(cases) == 260 and
         {row['case_id'] for row in cases} == phase.all_ids() and
         all(type(row.get('training_complete')) is bool for row in cases), 'all_260_outcomes')
    need(type(native) is list and len(native) == 26 and
         len({row['group_id'] for row in native}) == 26 and
         len({row['group_pointer']['path'] for row in native}) == 26 and
         all(row.get('root_commit') == root and row.get('native_cases') == 10 and
             row.get('all_owned_jobs_closed') is True for row in native), 'all_26_closed_groups')


def publication(folder, launch):
    request_path, publication_path = [folder/name for name in ('binding-publication-request.json', 'publication.json')]
    request, response, accepted = [h.read(folder/name) for name in
        ('binding-publication-request.json', 'publication.json', 'verified-publication.json')]
    root = pub.revision(response['execution_root_commit'])
    source = SDKS/root[:8]
    need(source.resolve(strict=True) == source and git(source, 'rev-parse', 'HEAD').decode().strip() == root and
         not git(source, 'status', '--porcelain', '--untracked-files=all').strip(), 'exact_clean_execution_sdk')
    verifier = h.sha(git(source, 'show', CONTROL_ROOT+':'+h.SCRIPTS+'main_group_matrix_publication.py'))
    need(launch.get('publication_helper_sha256') == verifier == request.get('verifier_sha256'), 'original_verifier')
    request_sha = h.sha(request_path.read_bytes())
    need(request.get('kind') == 'axone_main_group_matrix_publication_request' and
         type(request.get('schema_version')) is int and request['schema_version'] == 1 and
         response.get('kind') == 'axone_main_group_matrix_publication' and
         type(response.get('schema_version')) is int and response['schema_version'] == 1 and
         request.get('control_root_commit') == response.get('control_root_commit') == CONTROL_ROOT and
         request.get('branch') == response.get('branch') == pub.BRANCH and
         response.get('request_sha256') == request_sha, 'publication_scope')
    pub.publication_mode(request);pub.publication_mode(response)
    git(source, 'merge-base', '--is-ancestor', CONTROL_ROOT, root)
    modules = {name: git(source, 'ls-tree', root, '--', name).decode().split()[2] for name in pub.MODULES}
    for name in pub.MODULES:
        original = git(source, 'ls-tree', CONTROL_ROOT, '--', name).decode().split()[2]
        need(original == request['module_commits'][name] and
             (name == 'Bin' or modules[name] == original), 'published_library_or_control_gitlink')
    git(source/'Bin', 'merge-base', '--is-ancestor', request['module_commits']['Bin'], modules['Bin'])
    index = json.loads(git(source/'Bin', 'show', modules['Bin']+':'+pub.INDEX[4:]))
    names = set(request['generated_files'])
    need(names == pub.expected_names(index), 'published_file_inventory')
    pub.check_changes(git(source, 'diff', '--name-only', CONTROL_ROOT, root, '--').decode().splitlines(),
        git(source/'Bin', 'diff', '--name-only', request['module_commits']['Bin'], modules['Bin'], '--').decode().splitlines(), names)
    for name, expected in request['generated_files'].items():
        raw = git(source/'Bin', 'show', modules['Bin']+':'+pub.member(name)[4:])
        need(pub.record(raw) == expected, 'published_blob:'+name)
        if name not in (pub.INDEX, pub.PROTOCOL):pub.group_configuration(json.loads(raw), CONTROL_ROOT, Path(name).stem)
    expected = dict(kind='axone_main_group_matrix_verified_publication', schema_version=1, analysis_complete=True,
        execution_mode=pub.MODE, native_workers=10, reader_parallelism=1, control_root_commit=CONTROL_ROOT,
        execution_root_commit=root, branch=pub.BRANCH, module_commits=modules, request_sha256=request_sha,
        publication_record=pub.record(publication_path.read_bytes()), generated_files_verified=262,
        code_unchanged=True, models_executed=False)
    need(accepted == expected, 'verified_publication_changed')
    return source, root


def readback(data, folder, launch, state, progress, seal, owner_alive):
    terminal(state, progress, owner_alive)
    before = {name: record(folder/name) for name in FILES}
    source, root = publication(folder, launch)
    pointer_path = data/'Seals'/('main-group-matrix-'+root[:8]+'-execution-01')/'pointer.archive.json'
    pointer_record = record(pointer_path)
    pointer = h.verified_pointer(data, pointer_path, seal, False)
    matrix = h.read(h.member(data, pointer['attempt_relative'])/'result.json')
    inventory(matrix, root)
    index = phase.checked_index(source)
    context = SimpleNamespace(data=data, source=source, index=index, seal=seal)
    expected_rows = {row['case_id']: row for row in matrix['cases']}
    group_cases = set()
    for row in matrix['native_groups']:
        path = Path(row['group_pointer']['path'])
        need(record(path) == {k:row['group_pointer'][k] for k in ('bytes','sha256')} and
             groups.verify(data, path, seal, root, source) == row, 'actual_native_group_changed')
        group_pointer = h.read(path)
        members = set(h.read(h.member(data, group_pointer['attempt_relative'])/'result.json')['cases'])
        need(not group_cases & members, 'repeated_group_members')
        group_cases.update(members)
    need(group_cases == phase.all_ids(), 'actual_group_coverage')
    for selected in sorted(phase.all_ids()):
        need(batch.completed(context, selected, root) == expected_rows[selected], 'actual_independent_training_analysis:'+selected)
    need(before == {name: record(folder/name) for name in FILES} and record(pointer_path) == pointer_record,
         'predecessor_changed_during_readback')
    return {'kind': 'axone_completed_P4_readback', 'schema_version': 1, 'execution_root_commit': root,
            'training_cases': 260, 'closed_native_groups': 26, 'independent_P6_accepted': False,
            'classification_evaluated': False, 'matrix_pointer': {'path': str(pointer_path), **pointer_record},
            'matrix_manifest_sha256': pointer['manifest']['sha256'], 'control_records': before,
            'new_models_executed': False}
