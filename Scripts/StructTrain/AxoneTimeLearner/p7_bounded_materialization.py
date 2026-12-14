"""Read only declared P7 build objects; never traverse unrelated Git trees."""
import hashlib
import os
from pathlib import Path, PurePosixPath
import re
import subprocess
import sys

MIB = 1024**2
SCOPES = {'Tests/Integration',
          'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P6',
          'Configs/SpikeSamples/StructTrain/AxoneTimeLearner/P7'}


def need(value, reason):
    if not value:
        raise ValueError('P7_materialization_'+reason)


def declared(raw, scope, *, maximum_files, maximum_source_bytes):
    need(scope in SCOPES, 'source_scope')
    need(type(maximum_files) is int and 0 < maximum_files <= 60000 and
         type(maximum_source_bytes) is int and 0 < maximum_source_bytes <= 512*MIB, 'typed_finite_limits')
    need(type(raw) is bytes and 0 < len(raw) <= 16*MIB and raw.endswith(b'\0'), 'bounded_listing')
    rows={};total=0
    for item in raw.split(b'\0')[:-1]:
        need(item.count(b'\t') == 1, 'listing_record')
        header,encoded=item.split(b'\t');fields=header.decode('ascii').split()
        need(len(fields) == 4, 'listing_header')
        mode,kind,oid,size=fields;name=encoded.decode('utf-8');path=PurePosixPath(name)
        need(name.startswith(scope+'/') and path.as_posix() == name and not path.is_absolute() and
             '..' not in path.parts and not any(c in name for c in ('\\',':','\n','\r','\0')) and
             name not in rows, 'relative_unique_source_name')
        need(all(not part.endswith((' ','.')) and
                 not any(ord(c) < 32 or c in '<>"|?*' for c in part) and
                 re.fullmatch(r'(?:CON|PRN|AUX|NUL|COM[1-9]|LPT[1-9])',part.split('.')[0],re.IGNORECASE) is None
                 for part in path.parts), 'windows_source_name_alias')
        need(mode in ('100644','100755') and kind == 'blob' and re.fullmatch('[0-9a-f]{40}',oid), 'regular_blob')
        need(re.fullmatch('[0-9]+',size) is not None, 'integer_blob_size')
        length=int(size);need(0 <= length <= MIB, 'per_file_limit')
        rows[name]=dict(oid=oid,bytes=length);total+=length
        need(len(rows) <= maximum_files and total <= maximum_source_bytes, 'full_scope_budget')
    need(rows, 'nonempty_scope')
    return rows


def materialize(git_program, repository, commit, scope, destination, *, stderr_path,
                maximum_files, maximum_source_bytes, expected_files=None, expected_bytes=None):
    """The caller owns a bounded Job and a fresh destination namespace.

    The result has the existing native builder's {name: {bytes,sha256}} shape.
    File creation uses xb; an interrupted materialization is never adopted or
    retried in place. The caller preserves that attempt and selects a new one.
    """
    need(type(commit) is str and re.fullmatch('[0-9a-f]{40}',commit), 'source_commit')
    environment=dict(os.environ,GIT_NO_LAZY_FETCH='1',GIT_OPTIONAL_LOCKS='0')
    command=[str(git_program),'--no-optional-locks','-c','gc.auto=0','-c','maintenance.auto=false',
             '-C',str(repository),'--work-tree='+str(repository)]
    listing=subprocess.run(command+['ls-tree','-r','-l','-z',commit,'--',scope],capture_output=True,
                           env=environment,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    need(listing.returncode == 0 and not listing.stderr, 'complete_source_listing')
    rows=declared(listing.stdout,scope,maximum_files=maximum_files,maximum_source_bytes=maximum_source_bytes)
    total=sum(row['bytes'] for row in rows.values())
    if expected_files is not None:
        need(type(expected_files) is int and len(rows) == expected_files, 'measured_source_count_changed')
    if expected_bytes is not None:
        need(type(expected_bytes) is int and total == expected_bytes, 'measured_source_bytes_changed')
    destination=Path(destination)
    need(destination.is_dir() and not destination.is_symlink() and not destination.is_junction(), 'real_destination')
    checked={destination};result={}
    with Path(stderr_path).open('xb') as errors:
        process=subprocess.Popen(command+['cat-file','--batch'],stdin=subprocess.PIPE,stdout=subprocess.PIPE,
                                 stderr=errors,env=environment,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        try:
            for name,expected in rows.items():
                process.stdin.write((expected['oid']+'\n').encode('ascii'));process.stdin.flush()
                header=process.stdout.readline(1024).split()
                need(len(header) == 3 and header[0].decode('ascii') == expected['oid'] and
                     header[1] == b'blob' and header[2] == str(expected['bytes']).encode('ascii'), 'actual_blob_header')
                raw=process.stdout.read(expected['bytes'])
                need(len(raw) == expected['bytes'] and process.stdout.read(1) == b'\n', 'complete_blob_bytes')
                oid=hashlib.sha1(b'blob '+str(len(raw)).encode('ascii')+b'\0'+raw).hexdigest()
                need(oid == expected['oid'], 'actual_blob_oid')
                target=destination/name
                for parent in reversed(target.parents):
                    if parent == destination or not parent.is_relative_to(destination) or parent in checked:
                        continue
                    parent.mkdir(exist_ok=True)
                    need(parent.is_dir() and not parent.is_symlink() and not parent.is_junction(), 'source_parent_alias')
                    checked.add(parent)
                need(not target.is_symlink() and not target.is_junction(), 'source_file_alias')
                with target.open('xb') as stream:stream.write(raw)
                need(target.read_bytes() == raw, 'written_source_changed')
                result[name]=dict(bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())
        finally:
            failed=sys.exc_info()[0] is not None
            process.stdin.close();process.stdout.close()
            code=process.wait(timeout=30)
            if not failed:need(code == 0, 'blob_reader_natural_exit')
    need(Path(stderr_path).stat().st_size <= MIB and set(result) == set(rows), 'complete_materialization')
    return result
