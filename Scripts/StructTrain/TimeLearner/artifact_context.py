"""Job-scoped artifact resolution for existing path-based evidence readers."""
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from fnmatch import fnmatchcase
import io
from .artifact_ref import ArtifactResolver
from .trace_io import TraceError

_CURRENT=ContextVar('timelearner_artifact_resolver',default=None)


def _logical_path(path):
    path=Path(path).absolute();missing=[];parent=path
    while not parent.exists():
        if parent.is_symlink():raise TraceError('artifact_reference_symlink')
        if parent.parent==parent:raise FileNotFoundError(path)
        missing.append(parent.name);parent=parent.parent
    if any(p.is_symlink() for p in (parent,*parent.parents)):
        raise TraceError('artifact_reference_symlink')
    # Resolve the existing prefix, including Windows8.3 aliases, without
    # requiring a logical member's directories to have been materialized.
    return parent.resolve(strict=True).joinpath(*reversed(missing))


class _Scope:
    def __init__(self,root):
        from .native_evidence import parse_json_bytes,require
        from .model_identity import canonical_model_sha256
        self.root=Path(root).resolve(strict=True)
        execution=parse_json_bytes((self.root/'execution.json').read_bytes())
        require(type(execution) is dict and execution.get('sha256')==canonical_model_sha256(
            {k:v for k,v in execution.items() if k!='sha256'}),'artifact_execution_signature')
        records=execution['artifacts']
        require(type(records) is list and all(type(r) is dict and set(r)=={'path','bytes','sha256'} for r in records),
                'artifact_execution_records')
        self.records={r['path']:r for r in records}
        require(len(self.records)==len(records),'artifact_execution_duplicate_path')
        require('recording.nmrec' in self.records,'artifact_execution_container_missing')
        self.resolver=ArtifactResolver(self.root,[self.records['recording.nmrec']])

    def reference(self,path):
        from .native_evidence import require
        relative=_logical_path(path).relative_to(self.root).as_posix()
        record=self.records.get(relative)
        require(record is not None,'artifact_logical_path_not_declared')
        ref=self.resolver.reference_for(relative,'recording.nmrec')
        require(record['bytes']==ref['bytes'] and record['sha256']==ref['sha256'],'artifact_logical_binding_changed')
        return ref


@contextmanager
def artifact_scope(path):
    """Share one disk index during a complete audit; no process-global cache."""
    path=_logical_path(path);current=_CURRENT.get()
    if current is not None and path.is_relative_to(current.root):
        yield current;return
    directory=path if path.is_dir() else path.parent
    root=next((p for p in (directory,*directory.parents)
               if (p/'recording-envelope.json').is_file() and (p/'recording.nmrec').is_file()),None)
    if root is None:
        yield None;return
    scope=_Scope(root);token=_CURRENT.set(scope)
    try:yield scope
    finally:
        _CURRENT.reset(token);scope.resolver.close()


def read_member(path,*,maximum_bytes=16*1024**2):
    path=_logical_path(path)
    with artifact_scope(path) as scope:
        if scope is None:raise FileNotFoundError(path)
        ref=scope.reference(path)
        return scope.resolver.read_bytes(ref,maximum_bytes=maximum_bytes)


@contextmanager
def open_artifact(path,*,encoding=None,newline=None):
    """Read an ordinary file or verified member without materializing its bytes."""
    path=_logical_path(path)
    with artifact_scope(path) as scope:
        if path.is_file() and (scope is None or path.relative_to(scope.root).as_posix() not in scope.records):
            with path.open('rb' if encoding is None else 'r',**({} if encoding is None else dict(encoding=encoding,newline=newline))) as data:
                yield data
            return
        if scope is None:raise FileNotFoundError(path)
        relative=path.relative_to(scope.root).as_posix()
        if path.is_file():
            ref=dict(kind='nmsdk_artifact_ref',schema_version=1,storage='file',**scope.records[relative])
        else:ref=scope.reference(path)
        with scope.resolver.open(ref) as data:
            if encoding is None:yield data
            else:
                with io.TextIOWrapper(data,encoding=encoding,newline=newline) as text:yield text


def artifact_exists(path):
    path=_logical_path(path)
    if path.is_file():return True
    with artifact_scope(path) as scope:
        if scope is None or path.relative_to(scope.root).as_posix() not in scope.records:return False
        scope.reference(path)
        return True


def _matches(name,pattern):
    wanted=pattern.split('/');positions={0}
    def expand(values):
        result=set(values)
        for i in range(len(wanted)):
            if i in result and wanted[i]=='**':result.add(i+1)
        return result
    positions=expand(positions)
    for part in name.split('/'):
        following=set()
        for i in positions:
            if i<len(wanted):
                if wanted[i]=='**':following.add(i)
                elif fnmatchcase(part,wanted[i]):following.add(i+1)
        positions=expand(following)
    return len(wanted) in positions


def artifact_paths(root,pattern='*'):
    root=_logical_path(root)
    with artifact_scope(root) as scope:
        paths=set(root.glob(pattern))
        if scope is not None:
            for name in scope.resolver.paths('recording.nmrec'):
                path=scope.root/name
                if path.is_relative_to(root) and _matches(path.relative_to(root).as_posix(),pattern):paths.add(path)
        yield from sorted(paths)
