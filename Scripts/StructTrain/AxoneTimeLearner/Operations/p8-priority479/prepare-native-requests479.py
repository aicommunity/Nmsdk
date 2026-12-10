"""Prepare real historical requests for C++ decoding, never a physical freeze.

Reuses the accepted443 mapper and its existing807 Git input files. No old
suite, source-panel generation, P7, model, compiler or reservation is run.
"""
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
import traceback

sys.dont_write_bytecode = True
C = Path(r'C:\Projects\nmsdk-axone-control')
D = Path(r'E:\Nmsdk-AxoneTimeLearner-Data')
SDK = C.parent/'nmsdk-axone-sdks/4683d09e-p7read-01'
CACHE = C.parent/'nmsdk-axone-timelearner'
OWN = C/'p8-priority479-source-01'
OUT = D/'Reviews/p8-native-requests479-01'
JOB = C/'p8-native-requests479-job-01'
OLD = C/'evaluation-request443-source-01'
INPUT = D/'Reviews/evaluation-request443-01'
GIT = Path(r'C:\Program Files\Microsoft Visual Studio\2022\Community\Common7\IDE\CommonExtensions\Microsoft\TeamFoundation\Team Explorer\Git\cmd\git.exe')
MIB = 1024**2
TEST = 'Tests/Integration/Libraries/Test_PulseLib_AxoneArborHistoricalRequestMatrix.cpp'


def need(value, reason):
    if not value:raise ValueError('P8_requests479_'+reason)


def record(path, maximum=MIB):
    path = Path(path);before = path.stat()
    need(path.is_file() and all(not p.is_symlink() and not p.is_junction() for p in (path, *path.parents)) and
         0 <= before.st_size <= maximum, 'bounded_regular_file')
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for raw in iter(lambda:stream.read(MIB), b''):digest.update(raw)
    after = path.stat()
    need((before.st_ino, before.st_size, before.st_mtime_ns) == (after.st_ino, after.st_size, after.st_mtime_ns),
         'changed_during_read')
    return dict(bytes=before.st_size, sha256=digest.hexdigest())


def read(path):record(path);return json.loads(Path(path).read_bytes())


def encode(value):return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)+'\n').encode()


def save(path, value):
    raw = encode(value);need(len(raw) <= MIB and Path(path).parent == OUT, 'own_compact_output')
    with Path(path).open('xb') as stream:stream.write(raw)


def blob(repo, commit, name):
    done = subprocess.run([str(GIT), '-C', str(repo), 'show', commit+':'+name],
                          capture_output=True, timeout=60, creationflags=0x08000000)
    need(done.returncode == 0 and 0 < len(done.stdout) <= MIB, 'published_source')
    return done.stdout


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path);value = importlib.util.module_from_spec(spec)
    sys.modules[name] = value;spec.loader.exec_module(value);return value


def natural(job):
    return (job['execution'] == 'completed' and job['validity'] == 'valid' and type(job['returncode']) is int and
            job['returncode'] == 0 and job['all_processes_closed'] is True and job['descendants_terminated'] is False)


def declaration():
    source, policy = read(OWN/'source.json'), read(OWN/'protocol.json')
    need(source['kind'] == 'axone_P8_historical_native_requests479_source' and len(source['files']) == 2,
         'source_schema')
    need({r['workspace_path'] for r in source['files']} == {
        'Scripts/StructTrain/AxoneTimeLearner/Operations/p8-priority479/'+Path(__file__).name, TEST}, 'source_roster')
    for row in source['files']:
        path = OWN/row['name']
        need(record(path) == {k:row[k] for k in ('bytes', 'sha256')} and
             path.read_bytes() == blob(CACHE, source['root_commit'], row['workspace_path']), 'actual_source_bytes')
    need(Path(__file__).read_bytes() == (OWN/Path(__file__).name).read_bytes(), 'actual_entry')
    pair = subprocess.run([str(GIT), '-C', str(CACHE), 'rev-parse', source['root_commit']+':Bin'],
                          capture_output=True, timeout=60, creationflags=0x08000000)
    need(pair.returncode == 0 and pair.stdout.decode().strip() == source['bin_commit'], 'source_gitlink')
    need((OWN/'protocol.json').read_bytes() == blob(CACHE/'Bin', source['bin_commit'], source['policy_workspace_path']) and
         policy == dict(kind='axone_P8_historical_native_requests479_protocol', schema_version=1,
            input_panels=400, phase_requests=1920, input_files=807, spans_ms=[25,50,100,200,480],
            frequency_hz=20000, M=4, maximum_packet_bytes=32*MIB, maximum_total_packet_bytes=128*MIB,
            models_allowed=False, compiler_allowed=False, native_allowed=False,
            scientific_P8_admitted=False, actual_model_freeze_attested=False, P7_results_required=False,
            limits=dict(memory_bytes=2*1024**3, maximum_processes=4, maximum_wall_seconds=600)), 'published_policy')
    return source, policy


def accepted_mapper():
    proof_path = INPUT/'verification.json'
    need(record(proof_path) == dict(bytes=1084,sha256='03ddbd96d826ea414a19eabdc0252f7f6791c0e9223f74bd9ed7f814e25d0532'),
         'accepted443_proof')
    proof, owner = read(proof_path), read(C/'evaluation-request443-owner-01/result.json')
    job = C/'evaluation-request443-job-01'
    closed, identity, request = [read(job/name) for name in ('result.json', 'owned-process.json', 'request.json')]
    need(owner['complete'] is True and owner['finished'] is True and owner['owned_job'] == closed and natural(closed) and
         owner['verification'] == dict(path=str(proof_path), **record(proof_path)) and
         identity['creation_filetime'] == closed['process_times']['creation_filetime'] == '134413005411173045' and
         identity['job_name'] == request['job_name'] == closed['job_name'] and
         proof['complete'] is True and proof['all_panels_tested'] == 400 and proof['phase_requests_tested'] == 1920 and
         proof['source_tests'] == dict(tests_run=10,failures=0,errors=0,skipped=0), 'closed443_not_repeated')
    source_path = OLD/'source.json'
    need(record(source_path) == dict(bytes=4300,sha256='abf00959943afbb7c5d217f4b844d797110f228ee8e2d14a59532102ec13c553'),
         'accepted443_source_descriptor')
    source = read(source_path)
    need(source['root_commit'] == 'c8666a01d60e6d53c113dbbb5bc85903589edf62' and
         source['bin_commit'] == '63628554db5936b347259e32b4814b0465d102c8', 'accepted443_origin')
    names = ('p8_common_input_panels', 'p8_independent_evaluation', 'p8_native_evaluation_request')
    for name in names:
        row, = [r for r in source['files'] if r['name'] == name+'.py']
        need(record(OLD/row['name']) == {k:row[k] for k in ('bytes','sha256')} and
             (OLD/row['name']).read_bytes() == blob(CACHE,row.get('source_commit',source['root_commit']),row['workspace_path']),
             'accepted443_mapper_bytes')
    sys.path.insert(0, str(OLD))
    modules = [load(name,OLD/(name+'.py')) for name in names]
    inventory = INPUT/'input-inventory.json'
    need(record(inventory) == dict(bytes=188383,sha256='0106784a15940edce0a0eb3cce0377d3f8e540919c414bd6d52bc958e941c02d'),
         'accepted443_input_inventory')
    return modules, read(inventory), dict(proof=dict(path=str(proof_path), **record(proof_path)),
        source=dict(path=str(source_path), **record(source_path)), inventory=dict(path=str(inventory), **record(inventory)))


def metadata_freeze(source, raw, panel_id, panels):
    """Explicit engineering expectations, never trained or calibrated images."""
    digest = lambda role:hashlib.sha256(('metadata_only479/'+panel_id+'/'+role).encode()).hexdigest()
    return dict(kind='axone_p8_external_evaluation_freeze',schema_version=1,run_id='metadata_only479/'+panel_id,
        source_evaluation_record=panels.raw_record(raw),
        **{key:digest(key) for key in ('export_manifest_sha256','calibration_report_sha256','tree_sha256',
                                     'source_model_sha256','bindings_sha256')},
        recipients=[dict(receiver_id=r['receiver_id'], target_sample_id=r['target_sample_id'],
            model_sha256=digest(r['receiver_id']),threshold=1.,calibration_state='NoMeasuredGap') for r in source['recipients']])


def worker():
    state = dict(complete=False,finished=False,models_executed=False,compiler_executed=False,native_executed=False,
                 scientific_P8_admitted=False,actual_model_freeze_attested=False,P7_results_used=False)
    try:
        need(os.name == 'nt' and socket.gethostname().upper() == 'AQUA3060', 'server15_only')
        os.environ.update(GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0',PATH=str(GIT.parent)+os.pathsep+os.environ.get('PATH',''))
        own,policy = declaration();(panels,evaluation,mapper),inventory,evidence = accepted_mapper()
        scope = INPUT/'inputs/Bin'
        need(len(inventory) == 807 and sum(r['bytes'] for r in inventory.values()) == 74049309, 'full_actual_input_scope')
        for name,ref in inventory.items():need(record(scope/name) == ref, 'unchanged443_input')
        def raw(name):
            need(name in inventory, 'declared_input_only')
            path = scope/name;need(record(path) == inventory[name], 'input_bytes');return path.read_bytes()
        index = json.loads(raw(panels.PANEL_BASE+'index.json'))
        eval_index = json.loads(raw(evaluation.BASE+'index.json'))
        need(index['panel_count'] == eval_index['panel_count'] == 400, 'all400_panels')
        rows = {r['workspace_path']:r for r in eval_index['declarations']}
        expected = {panels.identifier(s,n,policy_name,offset) for s in panels.SPANS for n in panels.RECIPIENTS
                    for policy_name in panels.POLICIES for offset in range(8)}
        need(len(expected) == 400 and len(rows) == 400, 'full_panel_universe')
        packets,seen,total_requests,total_bytes = [],set(),0,0
        for span in panels.SPANS:
            path = OUT/('span'+str(span)+'-native-requests.jsonl');count=0;selected=set()
            with path.open('xb') as stream:
                stream.write(encode(dict(kind='axone_P8_historical_native_request_matrix',schema_version=1,
                    span_ms=span,frequency_hz=20000,M=4,expected_panels=80,expected_requests=384,
                    actual_model_freeze_attested=False,scientific_P8_admitted=False,models_allowed=False)))
                for n in panels.RECIPIENTS:
                    for policy_name in panels.POLICIES:
                        for offset in range(8):
                            panel_id = panels.identifier(span,n,policy_name,offset)
                            panel_raw = raw(panels.PANEL_BASE+panel_id+'.json')
                            name = evaluation.BASE+panel_id.replace('p8_inputs_','p8_eval_')+'.json'
                            need(name in rows, 'actual_evaluation_member');evaluation_raw=raw(name)
                            corpus_raw=raw(panels.corpus_path(span));source=json.loads(evaluation_raw)
                            frozen=encode(metadata_freeze(source,evaluation_raw,panel_id,panels))
                            need(panel_id not in seen, 'unique_panel');seen.add(panel_id);selected.add(panel_id)
                            for phase in evaluation.PHASES:
                                phase_row, = [r for r in source['phases'] if r['purpose'] == phase]
                                ordinals = range(len(phase_row['trials'])) if phase == 'ColdTargetReplay' else (None,)
                                for ordinal in ordinals:
                                    request=mapper.build(evaluation_raw,panel_raw,corpus_raw,frozen,phase,cold_index=ordinal)
                                    line=encode(dict(kind='axone_P8_historical_native_request_row',panel_id=panel_id,
                                        source_evaluation_record=inventory[name],phase=phase,cold_index=ordinal,request=request))
                                    need(len(line) <= MIB, 'one_request_budget');stream.write(line);count+=1
                                    need(stream.tell() <= policy['maximum_packet_bytes'], 'whole_span_packet_budget')
            need(count == 384 and len(selected) == 80, 'whole_span_scope')
            ref=record(path,policy['maximum_packet_bytes']);total_bytes+=ref['bytes'];total_requests+=count
            need(total_bytes <= policy['maximum_total_packet_bytes'], 'all_packet_budget')
            packets.append(dict(span_ms=span,panels=len(selected),requests=count,path=str(path),**ref))
        need(seen == expected and total_requests == 1920, 'all400_and1920_required')
        for name,ref in inventory.items():need(record(scope/name) == ref, 'source_inputs_changed')
        need(declaration()[0] == own, 'source_changed')
        save(OUT/'native-inputs.json',dict(kind='axone_P8_historical_native_request_packets',schema_version=1,
            producer_root=own['root_commit'],producer_bin=own['bin_commit'],panels=400,phase_requests=1920,packets=packets,
            input_evidence=evidence,actual_model_freeze_attested=False,scientific_P8_admitted=False))
        state.update(complete=True,producer_root=own['root_commit'],producer_bin=own['bin_commit'],panels=400,
            phase_requests=1920,input_files=807,source_inputs_unchanged=True,packet_bytes=total_bytes,
            packets=packets,manifest=dict(path=str(OUT/'native-inputs.json'),**record(OUT/'native-inputs.json')))
    except Exception:state['error']=traceback.format_exc()
    state['finished']=True;save(OUT/'verification.json',state)
    return 0 if state['complete'] else 1


def main():
    if sys.argv[1:] == ['--worker']:return worker()
    need(not sys.argv[1:], 'explicit_preparation');OUT.mkdir(exist_ok=False)
    sys.path.insert(0,str(SDK))
    from Scripts.StructTrain.AxoneTimeLearner.windows_owned_worker import OwnedWorker
    with OwnedWorker(python=sys.executable,entry=Path(__file__),arguments=['--worker'],output=JOB,
            memory_bytes=2*1024**3,maximum_processes=4,maximum_wall_seconds=600) as job:closed=job.wait()
    save(OUT/'owner.json',closed)
    return 0 if natural(closed) else 1


if __name__ == '__main__':raise SystemExit(main())
