"""Convert closed regular result trees to the production lossless primary wire.

No input is deleted. This reuses compact_native_primary/schema2 (XZ plus exact
content references), including its native restore path. File values, lexemes,
timestamps inside recordings and every original byte remain unchanged.
Filesystem links/reparse objects must receive a separate explicit migration;
they are rejected here rather than followed or silently omitted.
"""
import argparse
import hashlib
import json
import lzma
import os
from pathlib import Path
import stat
import tarfile

from . import portable_primary
from .external_archive import _native_path
from .generated_metadata import write_json_record


def _require(value, reason):
    if not value:
        raise ValueError(reason)


def _identity(s):
    return [str(s.st_dev), str(s.st_ino), s.st_size, s.st_mtime_ns,
            s.st_ctime_ns, s.st_nlink, s.st_mode]


def _snapshot(roots, maximum_files, maximum_bytes):
    files, identities = {}, {}
    total = 0
    for label, root in roots.items():
        portable_primary._name(label)
        _require('/' not in label, 'tree_bundle_root_label')
        root = Path(root).absolute()
        _require(root.resolve(strict=True) == root and root.is_dir() and
                 not root.is_symlink(), 'tree_bundle_source_root')
        pending = [root]
        while pending:
            parent = pending.pop()
            with os.scandir(_native_path(parent, long_descendants=True)) as entries:
                for entry in entries:
                    path = parent/entry.name
                    native = _native_path(path, long_descendants=True)
                    s = native.lstat()
                    _require(not stat.S_ISLNK(s.st_mode) and
                             not getattr(s, 'st_file_attributes', 0) & 1024,
                             'tree_bundle_link_requires_explicit_migration:'+str(path))
                    if stat.S_ISDIR(s.st_mode):
                        _require(s.st_dev == _native_path(root).stat().st_dev,
                                 'tree_bundle_separate_filesystem')
                        pending.append(path)
                    else:
                        _require(stat.S_ISREG(s.st_mode), 'tree_bundle_special_file')
                        name = label+'/'+path.relative_to(root).as_posix()
                        portable_primary._name(name)
                        files[name] = native; identities[name] = _identity(s)
                        total += s.st_size
                        _require(len(files) <= maximum_files and total <= maximum_bytes,
                                 'tree_bundle_source_budget')
    _require(files, 'tree_bundle_empty_sources')
    return files, identities


def verify_stream(bundle_path):
    """Verify every expanded member without allocating an expanded disk tree."""
    bundle_path = Path(bundle_path).resolve(strict=True)
    index = json.loads(bundle_path.read_bytes()); portable_primary._bundle_version(index)
    _require(index['kind'] == 'compact_native_primary' and index['schema_version'] == 2,
             'tree_bundle_production_wire_required')
    members = index['members']
    for name, row in members.items():
        portable_primary._name(name); portable_primary._record(row)
    archive = bundle_path.parent/'primary.tar.xz'
    _require(archive.stat().st_size == index['archive_bytes'] and
             portable_primary._sha(archive) == index['archive_sha256'], 'tree_bundle_archive_changed')
    seen = {}; literal = {}; byte_count = 0
    with lzma.open(archive, 'rb') as decoded:
        with tarfile.open(fileobj=decoded, mode='r|') as stream:
            for entry in stream:
                name = entry.name; portable_primary._name(name)
                _require(name in members and name not in seen, 'tree_bundle_member_inventory')
                expected = members[name]
                if entry.isreg():
                    _require(entry.size == expected['bytes'], 'tree_bundle_member_size')
                    digest = hashlib.sha256(); size = 0
                    source = stream.extractfile(entry)
                    for block in iter(lambda: source.read(1024**2), b''):
                        digest.update(block); size += len(block)
                    row = dict(bytes=size, sha256=digest.hexdigest())
                    _require(row == expected, 'tree_bundle_member_digest')
                    literal[name] = row; byte_count += size
                else:
                    _require(entry.islnk() and entry.size == 0 and entry.linkname in literal and
                             literal[entry.linkname] == expected, 'tree_bundle_content_reference')
                seen[name] = expected
        # Consume the entire codec stream, including its integrity footer.
        remaining = 0
        for padding in iter(lambda: decoded.read(1024**2), b''):
            remaining += len(padding)
            _require(remaining <= 1024**2 and not padding.strip(b'\0'), 'tree_bundle_trailing_data')
    _require(seen == members and byte_count == index['unique_content_bytes'] and
             sum(r['bytes'] for r in seen.values()) == index['expanded_bytes'],
             'tree_bundle_complete_expansion')
    return dict(kind='timelearner_primary_tree_stream_verification', schema_version=1,
                files=len(seen), unique_content_files=len(literal),
                expanded_bytes=index['expanded_bytes'], unique_content_bytes=byte_count,
                archive_bytes=index['archive_bytes'], all_original_bytes_verified=True,
                scientific_validity_inferred=False)


def create(roots, output, *, maximum_files=250000, maximum_bytes=256*1024**3):
    _require(type(roots) is dict and roots and type(maximum_files) is int and
             0 < maximum_files <= 1000000 and type(maximum_bytes) is int and
             0 < maximum_bytes <= 1024**4, 'tree_bundle_source_contract')
    output = Path(output).absolute()
    _require(not output.exists() and output.parent.resolve(strict=True) == output.parent,
             'tree_bundle_fresh_output')
    for root in roots.values():
        root = Path(root).absolute()
        _require(not output.is_relative_to(root) and not root.is_relative_to(output),
                 'tree_bundle_overlapping_output')
    files, before = _snapshot(roots, maximum_files, maximum_bytes)
    output.mkdir()
    bundle = portable_primary.create_native_bundle(files, output/'bundle',
        dictionary_bytes=8*1024**2, deduplicate_content=True)
    verified = verify_stream(output/'bundle/bundle.json')
    _, after = _snapshot(roots, maximum_files, maximum_bytes)
    _require(before == after, 'tree_bundle_source_namespace_or_metadata_changed')
    result = dict(kind='timelearner_consolidated_regular_tree', schema_version=1,
                  source_roots={label:str(Path(p).absolute()) for label,p in roots.items()},
                  bundle='bundle/bundle.json', verification=verified,
                  source_files_deleted=0, source_namespace_unchanged=True,
                  source_expanded_bytes=bundle['expanded_bytes'],
                  scientific_verdict=None)
    write_json_record(output/'result.json', result, output_root=output)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restore', action='store_true',
                        help='spec is a bundle.json; restore independent original files')
    parser.add_argument('spec', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args(argv)
    if args.restore:
        result = portable_primary.restore_native_bundle(args.spec, args.output,
            compatibility=portable_primary.RETAIN_ALIASES)
    else:
        roots = json.loads(args.spec.read_bytes())
        result = create(roots, args.output)
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
