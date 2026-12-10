"""Qualify the Train/Cal join on the first real, already completed Cal.

This metadata task appends lookup references to the retained Cal container.
It neither recalculates its seventeen windows nor declares a global winner.
"""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import sys


def write(path, value):
    with path.open('x', encoding='utf8', newline='\n') as stream:
        json.dump(value, stream, indent=2, allow_nan=False); stream.write('\n')


def run(controls):
    controls = controls.resolve(strict=True)
    q = json.loads((controls/'request.json').read_bytes())
    assert q['kind'] == 'dendr_timelearner2_actual_variant_source_join_gate' and q['schema_version'] in (1,2)
    worker4 = q['schema_version'] == 2
    assert q['worker_host'] == ('Worker4' if worker4 else 'M40')
    base = Path('/home/user/dendr-timelearner2') if worker4 else Path('/media/user/Data/Nmsdk-DendrTimeLearner-2-Work')
    host = Path('/home/user/Nmsdk-experiments') if worker4 else Path('/media/user/Data/TimeLearnerRefactor')
    assert controls.parent == base/'controls' and controls.name == q['job_id']
    assert q['unit'] == 'dendr-timelearner2-'+q['job_id']
    assert Path('/proc/self/cgroup').read_text().strip().split(':',2)[2].endswith('/'+q['unit']+'.service')
    assert hashlib.sha256(Path(__file__).read_bytes()).hexdigest() == q['worker_sha256']
    for name, sha in q['files'].items(): assert hashlib.sha256((controls/name).read_bytes()).hexdigest() == sha
    sdk = base/'sdk/historical-python-support-20261207-a1'; sys.dont_write_bytecode = True; sys.path.insert(0,str(sdk))
    from Scripts.StructTrain.TimeLearner.resource_reservations import Reservations
    from Scripts.StructTrain.TimeLearner.runtime import source_closure
    from Scripts.StructTrain.TimeLearner.study_archive import ArchiveContext
    from Scripts.StructTrain.TimeLearner.external_archive import store, resolve
    from Scripts.StructTrain.TimeLearner.native_evidence import load, require
    from Scripts.StructTrain.TimeLearner.generated_metadata import write_json_record
    for name in ('dendr_evaluation','dendr_variant_selection'):
        spec = importlib.util.spec_from_file_location('Scripts.StructTrain.TimeLearner.'+name,controls/(name+'.py'))
        module = importlib.util.module_from_spec(spec); sys.modules[spec.name] = module; spec.loader.exec_module(module)
    selection = sys.modules['Scripts.StructTrain.TimeLearner.dendr_variant_selection']
    ctx = ArchiveContext(Path('/mnt/disk2tb/Nmsdk-DendrTimeLearner-2-Data'),'dendr-timelearner2',
        q['archive_id'],q['storage_id'],'primary'); primary = ctx.checked(); before = source_closure(sdk)
    job = 'calibration-classic-ns-c1000pf-f2000-20261210-a1'
    published = primary/'runs'/job; cached = primary/'historical-input-cache'/job/'controller'
    output = base/'readbacks'/q['job_id']; require(not output.exists(),'variant_source_join_new_attempt_required'); output.mkdir()
    registry = Reservations.open_existing(host/'resource-reservations.sqlite3')
    volume = Reservations.open_existing(host/'resource-reservations-disk2tb.sqlite3'); lease = disk = None
    try:
        lease = registry.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access=a) for p,a in
            ((controls,'read'),(sdk,'read'),(output,'write'))],ttl_seconds=1800,
            demands=dict(slots=1,memory_bytes=2*1024**3,disk_bytes=1024**3))
        destination = primary/'runs'/q['job_id']
        disk = volume.reserve('dtl2-'+q['job_id'],[dict(path=str(p),access=a) for p,a in
            ((primary/'objects','write'),(published,'write'),(cached,'read'),(destination,'write'))],
            ttl_seconds=1800,demands=dict(disk_bytes=64*1024**2))
        write(output/'reservations.json',dict(worker=lease,primary=disk))
        terminal = load(controls/'Cal-terminal.json')
        refs = terminal['publication']['references']
        for logical, reference in refs.items():
            require(load(published/(logical+'.archive.json')) == reference,'variant_source_join_terminal_publication_changed')
        index = load(resolve(refs['bundle/bundle.json'],ctx))
        paths = {'scientific-result.json':cached/'result.json',
            'physical-model.json':cached/'cases/conversion/native/model.json',
            'characterisation-result.json':cached/'cases/characterisation/independent-evaluation.json'}
        retained = {}
        for name,path in paths.items():
            raw = path.read_bytes(); member = 'controller/'+path.relative_to(cached).as_posix()
            require(index['members'][member] == dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()),
                'variant_source_join_cached_member_changed')
            retained[name] = store(path,ctx)
        retained['terminal.json'] = store(controls/'Cal-terminal.json',ctx)
        for name,reference in retained.items():
            sidecar = published/(name+'.archive.json')
            if sidecar.exists(): require(load(sidecar) == reference,'variant_source_join_existing_reference_changed')
            else: write_json_record(sidecar,reference,output_root=published)
        train = primary/'runs/resource-pilot-classic-ns-c1000pf-f2000-20261207-a1'
        row = selection.comparison_row(ctx,training_terminal=load(train/'terminal.json.archive.json'),
            training_result=load(train/'scientific-result.json.archive.json'),Cal_terminal=retained['terminal.json'],
            Cal_result=retained['scientific-result.json'],frozen_model=retained['physical-model.json'],
            phase_results={'characterisation':retained['characterisation-result.json']})
        require(row['condition_id'] == 'dtl2_classic_span480_c1000pf_ns_canonical_b2048_f' and
            row['calibration_success'] is False and row['training_physical_windows'] == 312,
            'variant_source_join_wrong_actual_condition')
        require(source_closure(sdk) == before,'variant_source_join_SDK_changed')
        result = dict(kind='dendr_timelearner2_actual_variant_source_join_admission',schema_version=1,
            execution='completed',validity='valid',actual_condition=row,source_unchanged=True,
            retained_Cal_lookup_references=retained,all_120_comparison_conditions_available=False,
            global_variant_selected=False,native_model_calls=0,scientific_trains=0,scientific_verdict=None)
        write(output/'result.json',result); reference = store(output/'result.json',ctx)
        destination.mkdir(); write_json_record(destination/'admission.json.archive.json',reference,output_root=destination)
        write(output/'terminal.json',dict(**result,reference=reference))
    finally:
        if disk: volume.release(disk['token'],note='Existing Cal lookups and one real Train/Cal join retained; zero model calls')
        if lease: registry.release(lease['token'],note='One actual comparison-source join closed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__); parser.add_argument('controls',type=Path)
    run(parser.parse_args().controls)
