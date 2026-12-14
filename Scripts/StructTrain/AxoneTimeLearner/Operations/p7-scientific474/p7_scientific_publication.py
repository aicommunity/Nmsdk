"""Publish full P7 authority after actual qualification; launch once in its Job."""
import importlib.util
import json
from pathlib import Path
import socket
import sys
import traceback

sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
VIEW = C.parent/'nmsdk-axone-sdks/4683d09e-p7read-01'
OWN = C/'p7-scientific-publication474-source-01'
OPS = C/'p7-scientific-operations473-source-01'
PREPARE = D/'Reviews/p7-scientific-publication474-01'
MATRIX = D/'Reviews/p7-scientific-matrix474-01'
GIB = 1024**3
PROOF_SHA = 'ffb4047bcf14dc6bc4ce84907a06b66913a1592efb23e40d9889132ee1470c86'


def operations():
    sys.path[:0] = [str(OPS), str(VIEW), str(VIEW/'Scripts/StructTrain/AxoneTimeLearner')]
    spec = importlib.util.spec_from_file_location('P7_publication474_operations', OPS/'p7_scientific_operations.py')
    module = importlib.util.module_from_spec(spec);sys.modules[spec.name] = module;spec.loader.exec_module(module)
    return module


def declaration(op):
    source = op.read(OWN/'source.json')
    op.need(socket.gethostname().upper() == 'AQUA3060' and Path(__file__).resolve() == OWN/Path(__file__).name,
            'server15_publication_source')
    source, policy, refs = op.package(OWN, source['root_commit'], source['bin_commit'])
    op.need(source['kind'] == 'axone_P7_scientific_publication474_source' and
            {row['name'] for row in source['files']} == {'p7_scientific_publication.py',
                'prepare-p7-scientific474.py', 'run-p7-scientific474.py'} and
            policy == dict(kind='axone_P7_scientific_publication474_protocol', schema_version=1,
                cases=16740, groups=1674, prepare_models_allowed=False, closed473_required=True,
                separate_git_authority_required=True, automatic_native_retry_allowed=False,
                prepare_limits=dict(memory_bytes=3*GIB, maximum_processes=4, maximum_wall_seconds=300),
                matrix_limits=dict(memory_bytes=26*GIB, maximum_processes=64, maximum_wall_seconds=604800)),
            'published_full_scientific_driver')
    return source, policy, refs


def matrix_arguments(op):
    # Exact retained complete-control inputs; no new model training/build.
    family = 'p7wc-4683d09e-42780600b185'
    return ['--source-root', str(VIEW), '--data-root', str(D),
        '--runtime', str(D/'Reviews/p7-complete-corpus-macro463-build-02/runtime'),
        '--cache', str(C.parent/'nmsdk-axone-builds/686dbaf1-axone-packet-ready-release-01/CMakeCache.txt'),
        '--root-commit', op.ROOT,
        '--control-analysis-pointer', str(D/'Seals'/(family+'-aggregate-01')/'pointer.archive.json'),
        '--control-execution-pointer', str(D/'Seals'/(family+'-execution-01')/'pointer.archive.json'),
        '--slice-number', '1', '--recovery-number', '2']


def prepare_worker(op):
    state = dict(complete=False, finished=False, models_executed=False, compiler_executed=False)
    try:
        source, policy, refs = declaration(op);x = op.source_binding()
        proof_path = D/'Reviews/p7-scientific-operations473-01/verification.json'
        proof = op.read(proof_path);owner = op.read(proof_path.with_name('owner.json'))
        closed = op.read(C/'p7-scientific-operations473-job-01/result.json')
        op.need(op.record(proof_path)['sha256'] == PROOF_SHA and op.natural(owner) and owner == closed and
                proof['complete'] is True and proof['finished'] is True and
                proof['producer_root'] == x.source['root_commit'] and proof['producer_bin'] == x.source['bin_commit'] and
                proof['source_tests'] == dict(tests_run=10, failures=0, errors=0, skipped=0) and
                proof['actual_actor_probes_completed'] == 4 and proof['actual_parent_kernel_probe_passed'] is True and
                proof['operational_binding'] == x.binding, 'actual_accepted473_before_authority')
        value = op.authority_value(x, dict(kind='axone_P7_scientific_runtime_authority', schema_version=1,
            runtime_execution_allowed=True, automatic_native_retry_allowed=False,
            operational_root=x.source['root_commit'], operational_bin=x.source['bin_commit'],
            compiled_execution_root=op.ROOT, cases=16740, groups=1674, scope=x.scope.summary(),
            closed_operational_qualification=op.record(proof_path),
            matrix_entry=op.record(x.entry_paths['matrix']), matrix_arguments=matrix_arguments(op),
            matrix_limits=policy['matrix_limits'],
            publication_driver=dict(root_commit=source['root_commit'], bin_commit=source['bin_commit'],
                                    source_descriptor=op.record(OWN/'source.json'))))
        op.save(PREPARE/'runtime-authority-v1.json', value)
        op.unchanged(x)
        op.need(declaration(op)[2] == refs, 'publication_source_changed')
        state.update(complete=True, producer_root=source['root_commit'], producer_bin=source['bin_commit'],
                     candidate=op.record(PREPARE/'runtime-authority-v1.json'),
                     authority_installed=False, scientific_matrix_started=False)
    except Exception:state['error'] = traceback.format_exc()
    state['finished'] = True;op.save(PREPARE/'verification.json', state)
    return 0 if state['complete'] else 1


def main(role):
    op = operations()
    if sys.argv[1:] == ['--worker'] and role == 'prepare':return prepare_worker(op)
    op.need(not sys.argv[1:] and role in ('prepare', 'run') and
            Path(sys.argv[0]).resolve() == C/(role+'-p7-scientific474.py'), 'explicit_publication_role')
    source, policy, unused = declaration(op)
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    if role == 'prepare':
        PREPARE.mkdir(exist_ok=False)
        with OwnedWorker(python=sys.executable, entry=Path(sys.argv[0]), arguments=['--worker'],
                output=C/'p7-scientific-publication474-job-01', **policy['prepare_limits']) as job:
            closed = job.wait()
        op.save(PREPARE/'owner.json', closed)
    else:
        # All full-matrix validation and processing is inside this one actual
        # scientific Job. The small waiting parent adds no earlier Job deadline.
        value = op.read(op.AUTHORITY);publication = op.read(op.AUTHORITY_REFERENCE)
        op.need(value['publication_driver']['root_commit'] == source['root_commit'] and
                value['publication_driver']['bin_commit'] == source['bin_commit'] and
                value['publication_driver']['source_descriptor'] == op.record(OWN/'source.json') and
                value['matrix_arguments'] == matrix_arguments(op) and value['matrix_limits'] == policy['matrix_limits'] and
                value['runtime_execution_allowed'] is True and value['cases'] == 16740 and value['groups'] == 1674 and
                value['automatic_native_retry_allowed'] is False and
                publication['workspace_path'] == 'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7/runtime-authority-v1.json' and
                op.AUTHORITY.read_bytes() == op.blob(op.CACHE/'Bin', publication['bin_commit'], publication['workspace_path']) and
                value['matrix_entry'] == op.record(OPS/'matrix-p7-scientific473.py'), 'exact_published_matrix_configuration')
        MATRIX.mkdir(exist_ok=False)
        with OwnedWorker(python=sys.executable, entry=Path(value['matrix_entry']['path']),
                arguments=value['matrix_arguments'], output=C/'p7-scientific-matrix474-job-01',
                **policy['matrix_limits']) as job:
            closed = job.wait()
        op.save(MATRIX/'owner.json', closed)
    # Model outcome and complete scientific reading remain the matrix's own
    # results; a natural outer closure is not a scientific success certificate.
    return 0 if op.natural(closed) else 1
