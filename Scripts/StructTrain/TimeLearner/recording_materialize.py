"""Explicit exact-byte export for tools that require a physical file tree.

An exported tree is a transport view, not a new native execution. Its external
receipt binds the original signed execution and each exported file. Failed
exports remain visibly unfinished; source data is never rewritten.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
from .artifact_context import artifact_scope
from .model_identity import canonical_model_sha256
from .native_evidence import load,require
from .recording_audit import audit_recording_artifacts
from .runtime import file_record


def materialize(directory,output,*,maximum_bytes,include_files=False,receipt=None):
    directory=Path(directory).resolve(strict=True)
    output=Path(output).absolute();output=output.parent.resolve(strict=True)/output.name
    receipt=Path(receipt).absolute() if receipt is not None else output.with_name(output.name+'.receipt.json')
    receipt=receipt.parent.resolve(strict=True)/receipt.name
    require(type(maximum_bytes) is int and maximum_bytes>=0 and type(include_files) is bool,'materialize_budget')
    require(not output.exists() and not output.is_symlink() and not receipt.exists() and not receipt.is_symlink(),
            'materialize_output_exists')
    require(not receipt.is_relative_to(output) and not output.is_relative_to(directory) and
            not receipt.is_relative_to(directory),'materialize_output_scope')
    execution_path=directory/'execution.json';pinned_execution=file_record(execution_path)
    execution=load(execution_path)
    require(execution.get('sha256')==canonical_model_sha256({k:v for k,v in execution.items() if k!='sha256'}),
            'materialize_execution_signature')
    audit_recording_artifacts(directory,execution)
    # Use one verified disk index throughout the export. The declared budget
    # applies to exact uncompressed output bytes, including ordinary files.
    with artifact_scope(directory) as scope:
        require(scope is not None,'materialize_recording_scope_missing')
        members={name for name in scope.resolver.paths('recording.nmrec')}
        records={r['path']:r for r in execution['artifacts']}
        require(file_record(execution_path)==pinned_execution,'materialize_execution_changed')
        if include_files:
            records['execution.json']=dict(path='execution.json',bytes=pinned_execution['size'],sha256=pinned_execution['sha256'])
        selected=sorted(records if include_files else members)
        total=sum(records[name]['bytes'] for name in selected)
        require(total<=maximum_bytes,'materialize_byte_budget_exhausted')
        pending=receipt.with_name(receipt.name+'.pending')
        require(not pending.exists() and not pending.is_symlink(),'materialize_receipt_pending_exists')
        output.mkdir()
        with pending.open('x',encoding='utf-8',newline='\n') as report:
            header=dict(kind='nmsdk_recording_materialization',schema_version=1,
                        source_execution_sha256=execution['sha256'],
                        source_container=records['recording.nmrec'],
                        include_files=include_files,native_execution=False,scientific_verdict=None)
            report.write(json.dumps(header,ensure_ascii=False)[:-1]+',"files":[')
            for i,name in enumerate(selected):
                record=records[name]
                if name in members:ref=scope.reference(directory/name)
                else:ref=dict(kind='nmsdk_artifact_ref',schema_version=1,storage='file',**record)
                # JSON counters are exact doubles in native manifests. The
                # resolver's file contract requires an actual integer count.
                ref['bytes']=int(ref['bytes'])
                target=output/name;target.parent.mkdir(parents=True,exist_ok=True)
                scope.resolver.materialize(ref,target)
                if i:report.write(',')
                report.write(json.dumps(record,ensure_ascii=False))
            require(file_record(execution_path)==pinned_execution,'materialize_execution_changed')
            report.write('],"bytes":'+str(int(total))+',"closed":true}\n')
            report.flush();os.fsync(report.fileno())
        os.link(pending,receipt);pending.unlink()
    return dict(output=str(output),receipt=str(receipt),files=len(selected),bytes=int(total),
                receipt_sha256=hashlib.sha256(receipt.read_bytes()).hexdigest(),native_execution=False,scientific_verdict=None)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--maximum-bytes',type=int,required=True)
    parser.add_argument('--include-files',action='store_true');parser.add_argument('--receipt',type=Path)
    args=parser.parse_args(argv)
    print(json.dumps(materialize(args.directory,args.output,maximum_bytes=args.maximum_bytes,
                                include_files=args.include_files,receipt=args.receipt),ensure_ascii=False))
    return 0


if __name__=='__main__':raise SystemExit(main())
