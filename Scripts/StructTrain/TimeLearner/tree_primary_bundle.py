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
import re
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


def _snapshot(roots, maximum_files, maximum_bytes, allow_internal_file_aliases,
              preserve_known_links=False, archive_root=None):
    files, identities, links, structured = {}, {}, {}, {}
    primary = None
    if preserve_known_links:
        from . import external_archive as archive
        _require(archive_root is not None, 'tree_bundle_link_archive_root_required')
        primary = archive._root(archive_root)
    total = 0
    for label, root in roots.items():
        portable_primary._name(label)
        _require('/' not in label, 'tree_bundle_root_label')
        _require(label != '.nmsdk-external-objects', 'tree_bundle_reserved_root_label')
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
                    name = label+'/'+path.relative_to(root).as_posix()
                    if stat.S_ISLNK(s.st_mode) and preserve_known_links:
                        target = native.resolve(strict=True)
                        native_root = _native_path(root, long_descendants=True).resolve(strict=True)
                        row = None; text = os.readlink(native)
                        if target.is_relative_to(native_root) and target.is_dir():
                            relative = target.relative_to(native_root)
                            row = dict(kind='internal_directory', target=text,original_absolute=Path(text).is_absolute(),
                                resolved_member=label+('/'+relative.as_posix() if relative.parts else ''))
                        elif target.is_relative_to(primary) and target.is_file():
                            relative = target.relative_to(primary).as_posix()
                            match = re.fullmatch(r'objects/sha256/([0-9a-f]{2})/([0-9a-f]{64})', relative)
                            _require(match and match[1] == match[2][:2], 'tree_bundle_link_archive_object_path')
                            ref = dict(kind=archive.REFERENCE_KIND,schema_version=1,
                                archive_root=archive.DEFAULT_ROOT,object=relative,
                                sha256=match[2],bytes=target.stat().st_size)
                            archive.resolve(ref, primary)
                            row = dict(kind='external_archive_object', target=text,original_absolute=Path(text).is_absolute(),reference=ref)
                        if row is not None:
                            structured[name] = row
                            identities[name] = dict(identity=_identity(s), structured_link=row)
                            _require(len(files)+len(structured) <= maximum_files,
                                     'tree_bundle_source_budget')
                            continue
                    if stat.S_ISLNK(s.st_mode) and allow_internal_file_aliases:
                        target = native.resolve(strict=True)
                        native_root = _native_path(root, long_descendants=True).resolve(strict=True)
                        _require(target.is_relative_to(native_root) and target.is_file() and
                                 not target.is_symlink(), 'tree_bundle_external_or_directory_link:'+str(path))
                        text = os.readlink(native)
                        links[name] = dict(target=text, original_absolute=Path(text).is_absolute(),
                            resolved_member=label+'/'+target.relative_to(native_root).as_posix())
                        files[name] = target
                        identities[name] = dict(identity=_identity(s), link=links[name])
                        total += target.stat().st_size
                        _require(len(files)+len(structured) <= maximum_files and total <= maximum_bytes,
                                 'tree_bundle_source_budget')
                        continue
                    _require(not stat.S_ISLNK(s.st_mode) and
                             not getattr(s, 'st_file_attributes', 0) & 1024,
                             'tree_bundle_link_requires_explicit_migration:'+str(path))
                    if stat.S_ISDIR(s.st_mode):
                        _require(s.st_dev == _native_path(root).stat().st_dev,
                                 'tree_bundle_separate_filesystem')
                        pending.append(path)
                    else:
                        _require(stat.S_ISREG(s.st_mode), 'tree_bundle_special_file')
                        portable_primary._name(name)
                        files[name] = native; identities[name] = _identity(s)
                        total += s.st_size
                        _require(len(files)+len(structured) <= maximum_files and total <= maximum_bytes,
                                 'tree_bundle_source_budget')
    _require(files, 'tree_bundle_empty_sources')
    return files, identities, links, structured


def verify_stream(bundle_path, *, archive_root=None):
    """Verify every expanded member without allocating an expanded disk tree."""
    bundle_path = Path(bundle_path).resolve(strict=True)
    index = json.loads(bundle_path.read_bytes()); portable_primary._bundle_version(index)
    _require(index['kind'] == 'compact_native_primary' and index['schema_version'] == 2,
             'tree_bundle_production_wire_required')
    members = index['members']
    for name, row in members.items():
        portable_primary._name(name); portable_primary._record(row)
    from .external_archive import locate
    archive = locate(bundle_path.parent/'primary.tar.xz', archive_root)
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


def create(roots, output, *, maximum_files=250000, maximum_bytes=256*1024**3,
           allow_internal_file_aliases=False, preserve_known_links=False, archive_root=None):
    _require(type(roots) is dict and roots and type(maximum_files) is int and
             0 < maximum_files <= 1000000 and type(maximum_bytes) is int and
             0 < maximum_bytes <= 1024**4 and type(allow_internal_file_aliases) is bool and
             type(preserve_known_links) is bool,
             'tree_bundle_source_contract')
    output = Path(output).absolute()
    _require(not output.exists() and output.parent.resolve(strict=True) == output.parent,
             'tree_bundle_fresh_output')
    for root in roots.values():
        root = Path(root).absolute()
        _require(not output.is_relative_to(root) and not root.is_relative_to(output),
                 'tree_bundle_overlapping_output')
    files, before, links, structured = _snapshot(roots, maximum_files, maximum_bytes,
        allow_internal_file_aliases, preserve_known_links, archive_root)
    output.mkdir()
    bundle = portable_primary.create_native_bundle(files, output/'bundle',
        dictionary_bytes=8*1024**2, deduplicate_content=True)
    verified = verify_stream(output/'bundle/bundle.json')
    _, after, after_links, after_structured = _snapshot(roots, maximum_files, maximum_bytes,
        allow_internal_file_aliases, preserve_known_links, archive_root)
    _require(before == after, 'tree_bundle_source_namespace_or_metadata_changed')
    _require(links == after_links, 'tree_bundle_source_links_changed')
    _require(structured == after_structured, 'tree_bundle_source_links_changed')
    result = dict(kind='timelearner_consolidated_regular_tree', schema_version=2 if structured else 1,
                  source_roots={label:str(Path(p).absolute()) for label,p in roots.items()},
                  bundle='bundle/bundle.json', verification=verified,
                  source_files_deleted=0, source_namespace_unchanged=True,
                  source_expanded_bytes=bundle['expanded_bytes'],
                  filesystem_links=links,
                  link_policy='explicit-internal-file-aliases-with-original-link-records-v1',
                  scientific_verdict=None)
    if structured:
        result['structured_filesystem_links'] = structured
    write_json_record(output/'result.json', result, output_root=output)
    return result


def restore(source, output, *, restore_links=False, archive_root=None,
            maximum_external_bytes=8*1024**3):
    """Restore original bytes, optionally restoring recorded internal file links.

    A bare bundle.json retains the standard independent-file view. result.json
    additionally carries the original source-root and link mapping. Absolute
    old targets are translated to the new owned output, never followed back to
    another server's tree. Original target text remains in the source metadata.
    """
    source = Path(source).resolve(strict=True)
    meta = json.loads(source.read_bytes())
    if meta.get('kind') == 'timelearner_consolidated_regular_tree':
        _require(meta.get('schema_version') in (1,2) and meta['bundle'] == 'bundle/bundle.json',
                 'tree_bundle_restore_schema')
        bundle_path = source.parent/'bundle/bundle.json'; links = meta.get('filesystem_links', {})
        structured = meta.get('structured_filesystem_links', {})
        _require(type(structured) is dict and
                 ((meta['schema_version'] == 1 and not structured) or
                  (meta['schema_version'] == 2 and bool(structured))), 'tree_bundle_structured_links_schema')
    else:
        bundle_path = source; links = {}; structured = {}
    index = json.loads(bundle_path.read_bytes())
    external = []
    for name,row in structured.items():
        portable_primary._name(name)
        _require(name not in index['members'] and not any(n.startswith(name+'/')
                 for n in index['members']), 'tree_bundle_structured_link_collision')
        _require(row.get('kind') in ('internal_directory','external_archive_object') and
                 type(row.get('target')) is str, 'tree_bundle_structured_link_kind')
        if row['kind'] == 'external_archive_object':
            from . import external_archive as archive
            archive.validate_reference(row['reference']); external.append(row['reference'])
        else:portable_primary._name(row['resolved_member'])
    _require(type(maximum_external_bytes) is int and maximum_external_bytes >= 0 and
             sum(r['bytes'] for r in external) <= maximum_external_bytes,
             'tree_bundle_external_restore_budget')
    for ref in external:archive.resolve(ref, archive_root)
    result = portable_primary.restore_native_bundle(bundle_path, output,
        compatibility=portable_primary.RETAIN_ALIASES)
    root = Path(output).resolve(strict=True); translated = 0
    if restore_links:
        for name, row in links.items():
            portable_primary._name(name); portable_primary._name(row['resolved_member'])
            _require(name in index['members'] and row['resolved_member'] in index['members'] and
                     index['members'][name] == index['members'][row['resolved_member']],
                     'tree_bundle_link_content_binding')
            alias = root/name; target = root/row['resolved_member']
            _require(alias.resolve(strict=True).is_relative_to(root) and
                     target.resolve(strict=True).is_relative_to(root) and alias != target,
                     'tree_bundle_restore_link_scope')
            text = row['target']
            if row['original_absolute']:
                text = os.path.relpath(target, alias.parent); translated += 1
            _require(not Path(text).is_absolute() and
                     (alias.parent/text).resolve(strict=True) == target.resolve(strict=True),
                     'tree_bundle_restore_link_target')
            temporary = alias.with_name(alias.name+'.restore-link')
            _require(not temporary.exists() and not temporary.is_symlink(), 'tree_bundle_restore_link_collision')
            temporary.symlink_to(text); os.replace(temporary, alias)
    materialized = {}; directory_links = 0
    for name,row in structured.items():
        alias = root/name
        _require(not alias.exists() and not alias.is_symlink() and
                 alias.resolve(strict=False).is_relative_to(root), 'tree_bundle_structured_restore_scope')
        alias.parent.mkdir(parents=True,exist_ok=True)
        if row['kind'] == 'external_archive_object':
            ref = row['reference']
            if restore_links:
                target = root/'.nmsdk-external-objects'/ref['sha256']
                if ref['sha256'] not in materialized:
                    archive.materialize(ref,target,archive_root);materialized[ref['sha256']]=ref['bytes']
                alias.symlink_to(os.path.relpath(target,alias.parent))
            else:
                archive.materialize(ref,alias,archive_root);materialized[name]=ref['bytes']
        elif restore_links:
            target = root/row['resolved_member']
            _require(target.resolve(strict=False).is_relative_to(root), 'tree_bundle_directory_link_escape')
            target.mkdir(parents=True,exist_ok=True)
            _require(target.is_dir() and target.resolve(strict=True).is_relative_to(root),
                     'tree_bundle_directory_link_escape')
            alias.symlink_to(os.path.relpath(target,alias.parent),target_is_directory=True)
            directory_links += 1
    return dict(result, filesystem_links_restored=len(links)+len(structured) if restore_links else 0,
                original_absolute_link_targets_translated=translated+
                    (sum(bool(r.get('original_absolute'))for r in structured.values())if restore_links else 0),
                original_link_records_preserved=bool(links or structured),
                external_objects_materialized=len(materialized),
                external_materialized_bytes=sum(materialized.values()),
                directory_links_restored=directory_links,
                directory_links_not_restored=sum(r['kind']=='internal_directory'for r in structured.values())-directory_links)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--restore', action='store_true',
                        help='spec is a bundle.json; restore independent original files')
    parser.add_argument('--restore-links', action='store_true')
    parser.add_argument('--allow-internal-file-aliases', action='store_true')
    parser.add_argument('--preserve-known-links', action='store_true')
    parser.add_argument('--archive-root', type=Path)
    parser.add_argument('--maximum-external-bytes', type=int, default=8*1024**3)
    parser.add_argument('spec', type=Path)
    parser.add_argument('output', type=Path)
    args = parser.parse_args(argv)
    if args.restore:
        result = restore(args.spec, args.output, restore_links=args.restore_links,
            archive_root=args.archive_root, maximum_external_bytes=args.maximum_external_bytes)
    else:
        roots = json.loads(args.spec.read_bytes())
        result = create(roots, args.output, allow_internal_file_aliases=args.allow_internal_file_aliases,
            preserve_known_links=args.preserve_known_links, archive_root=args.archive_root)
    print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
