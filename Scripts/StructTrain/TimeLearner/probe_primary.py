"""Explicit portable report copies; binary analysis never creates a CSV."""
from contextlib import contextmanager
import hashlib
import json
from pathlib import Path, PurePosixPath
from .artifact_context import artifact_scope, artifact_exists, read_member
from .artifact_ref import ArtifactResolver
from .native_evidence import load, require
from .runtime import file_record


def small_source_bytes(path, maximum_bytes=16*1024**2):
    path=Path(path)
    if not path.is_file():
        return read_member(path,maximum_bytes=maximum_bytes)
    require(not path.is_symlink() and path.stat().st_size<=maximum_bytes,'probe_report_source_budget')
    with path.open('rb') as stream:
        raw=stream.read(maximum_bytes+1)
    require(len(raw)<=maximum_bytes,'probe_report_source_budget')
    return raw


class ProbePrimarySource:
    def __init__(self,resolver,reference,original=None):
        self.resolver,self.reference,self.original=resolver,reference,original
        self.source_sha256=(reference['sha256'] if original is None else hashlib.sha256(original).hexdigest())

    def copy(self,primary):
        binary=self.original is not None or self.reference['path'].endswith('.nmrec')
        name='trace.nmrec' if binary else 'trace.csv'
        self.resolver.materialize(self.reference,primary/name)
        if self.original is not None:
            value=json.loads(self.original);value['container']='trace.nmrec'
            (primary/'trace.nmtrace').write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
            (primary/'source-trace.nmtrace').write_bytes(self.original)
            name='trace.nmtrace'
        return name


@contextmanager
def primary_trace_source(path):
    path=Path(path)
    with artifact_scope(path) as scope:
        if not artifact_exists(path):
            path=path.with_suffix('.nmtrace')
        if path.suffix not in ('.nmrec','.nmtrace') and not path.is_file():
            require(scope is not None,'probe_report_trace_missing')
            yield ProbePrimarySource(scope.resolver,scope.reference(path))
            return
        original=None
        if path.suffix=='.nmtrace':
            original=small_source_bytes(path);ref=load(path)
            require(set(ref)=={'kind','schema_version','container','stream','packet_trial_id'} and
                    ref['kind']=='nmsdk_trace_reference' and type(ref['schema_version']) is int and ref['schema_version']==1,
                    'invalid_probe_trace_reference')
            name=ref['container']
            require(type(name) is str and '\\' not in name and ':' not in name and not PurePosixPath(name).is_absolute()
                    and all(p not in ('','.','..') for p in name.split('/')),'probe_container_escape')
            root=scope.root if scope is not None and not path.is_file() else path.parent.resolve(strict=True)
            path=root/name
            require(path.resolve(strict=True).is_relative_to(root),'probe_container_escape')
        require(path.is_file() and not path.is_symlink(),'probe_report_trace_missing')
        if scope is not None and path.resolve(strict=True).is_relative_to(scope.root):
            name=path.resolve(strict=True).relative_to(scope.root).as_posix()
            bound=scope.records.get(name)
            require(bound is not None,'probe_report_container_not_declared')
            resolver=scope.resolver;owned=False
        else:
            name=path.name;row=file_record(path);bound=dict(path=name,bytes=row['size'],sha256=row['sha256'])
            resolver=ArtifactResolver(path.parent);owned=True
        reference=dict(kind='nmsdk_artifact_ref',schema_version=1,storage='file',**bound)
        try:
            yield ProbePrimarySource(resolver,reference,original)
        finally:
            if owned:resolver.close()
