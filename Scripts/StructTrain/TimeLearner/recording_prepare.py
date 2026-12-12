"""Explicitly wrap an existing signed native job; never launch a calculation."""
import argparse
import json
from pathlib import Path
from .native_evidence import load
from .recording_policy import wrap_job, default_policy, legacy_policy


def write_recorded_matrix(specification_path, output, policy=None):
    """New-runner matrix preparation; retain the old generator's physical jobs."""
    from .prepare import prepare_matrix
    from .recording_policy import validate_policy
    from .native_calibration_worker import _write, _record, _signed
    from .model_identity import canonical_model_sha256
    specification = load(Path(specification_path).resolve(strict=True))
    effective = validate_policy(default_policy() if policy is None else policy)
    physical = prepare_matrix(specification)
    jobs = {name: wrap_job(job, effective) for name, job in physical.items()}
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=False)
    _write(output/'specification.json', specification)
    _write(output/'recording-policy.json', effective)
    (output/'jobs').mkdir()
    for name, job in jobs.items():
        _write(output/'jobs'/(name+'.json'), job)
    capabilities = ['recording-envelope-v1',
                    'legacy-recording-v1' if effective['format']=='legacy' else 'nmrec-v1']
    if effective['diagnostics']['components']:
        capabilities.append('addressed-component-numeric-v1')
    manifest = _signed(dict(kind='timelearner_recorded_prepared_matrix', schema_version=1,
        specification_sha256=canonical_model_sha256(specification), recording=effective,
        job_sha256={name: job['sha256'] for name, job in jobs.items()},
        physical_job_sha256={name: job['sha256'] for name, job in physical.items()},
        required_runtime_capabilities=capabilities,
        reference_policy='repeat_nonreference_keep_last', runtime_checked=False,
        effective_model_checked=False, training_started=False,
        artifacts=[_record(p, output) for p in sorted(output.rglob('*')) if p.is_file()],
        evaluation_verdict=None))
    _write(output/'manifest.json', manifest)
    return manifest


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('job',type=Path)
    parser.add_argument('output',type=Path)
    selection=parser.add_mutually_exclusive_group()
    selection.add_argument('--policy',type=Path)
    selection.add_argument('--legacy',action='store_true',help='Create a fresh job with an explicit legacy recording policy')
    parser.add_argument('--matrix',action='store_true',
                        help='Prepare a new recorded matrix from an unchanged native matrix specification')
    parser.add_argument('--proof-sources',type=Path,
                        help='Explicit source declaration list; output is then a fresh directory containing job.json')
    parser.add_argument('--proof-source-root',type=Path,help='Read-only root for the declared source carriers')
    parser.add_argument('--maximum-proof-source-bytes',type=int,help='Explicit disk budget for copied input carriers')
    args=parser.parse_args(argv)
    source_options=(args.proof_sources,args.proof_source_root,args.maximum_proof_source_bytes)
    if any(v is not None for v in source_options) and not all(v is not None for v in source_options):
        parser.error('proof sources require --proof-sources, --proof-source-root and --maximum-proof-source-bytes')
    if args.maximum_proof_source_bytes is not None and args.maximum_proof_source_bytes<=0:
        parser.error('--maximum-proof-source-bytes must be positive')
    if args.matrix and any(v is not None for v in source_options):
        parser.error('cold matrix preparation does not accept external recognition proof sources')
    policy=load(args.policy) if args.policy else legacy_policy() if args.legacy else default_policy()
    if args.matrix:
        manifest=write_recorded_matrix(args.job,args.output,policy)
        print(manifest['sha256'])
        return 0
    envelope=wrap_job(load(args.job),policy)
    target=args.output
    if args.proof_sources is not None:
        import hashlib
        from .recording_source_jobs import wrap_source_job,snapshot_source_envelope,CAPABILITY,_signed
        declarations=args.proof_sources.read_bytes()
        from .native_evidence import parse_json_bytes
        source_envelope=wrap_source_job(envelope,parse_json_bytes(declarations))
        # A failed copy leaves its fresh directory for diagnosis. Publish the
        # signed job only after every carrier/index/content ID has been checked.
        args.output.mkdir()
        envelope=snapshot_source_envelope(source_envelope,args.proof_source_root,args.output,
                                         maximum_bytes=args.maximum_proof_source_bytes)
        target=args.output/'job.json'
        receipt=_signed(dict(kind='nmsdk_recorded_source_preparation',schema_version=1,
            envelope_sha256=envelope['sha256'],physical_job_sha256=envelope['job']['job']['sha256'],
            source_declarations_sha256=hashlib.sha256(declarations).hexdigest(),
            maximum_copy_bytes=args.maximum_proof_source_bytes,required_runtime_capability=CAPABILITY,
            recording_sources=envelope['recording_sources'],native_execution=False,scientific_verdict=None))
        with (args.output/'source-preparation.json').open('x',encoding='utf-8',newline='\n') as stream:
            json.dump(receipt,stream,ensure_ascii=False,allow_nan=False,indent=2);stream.write('\n')
    # Validate all inputs before creating output. Exclusive creation preserves
    # existing jobs and callers may inspect the exact inner signature.
    with target.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(envelope,stream,ensure_ascii=False,allow_nan=False,indent=2)
        stream.write('\n')
    print(envelope['sha256'])
    return 0


if __name__=='__main__':
    raise SystemExit(main())
