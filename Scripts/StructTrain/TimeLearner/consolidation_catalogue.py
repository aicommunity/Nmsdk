"""Locate historical source paths and restore verified Data4 case packages.

No source or archive object is deleted or rewritten. The caller owns resource
admission for the declared expanded/cache budget. Restoring bytes establishes
content integrity, not the scientific validity of a historical experiment.
"""
import argparse
import json
from pathlib import Path, PurePosixPath, PureWindowsPath

from . import external_archive as archive
from .tree_primary_bundle import restore as restore_tree
from .generated_metadata import write_json_record


def _require(value, reason):
    if not value:
        raise ValueError(reason)


def _source_path(value):
    _require(type(value) is str and value and not any(c in value for c in '\0\r\n'),
             'catalogue_source_path')
    windows = PureWindowsPath(value)
    path = windows if windows.drive else PurePosixPath(value)
    _require(path.is_absolute() and '..' not in path.parts, 'catalogue_source_path')
    return path


def load_catalogue(path):
    data = json.loads(Path(path).read_bytes())
    _require(data.get('kind') == 'TimeLearner_Data4_host_results_catalogue' and
             data.get('schema_version') == 1 and type(data.get('cases')) is list,
             'catalogue_schema')
    identifiers = []
    for case in data['cases']:
        _require(type(case.get('case')) is str and case['case'] and
                 type(case.get('original_source_roots')) is dict and
                 case['original_source_roots'], 'catalogue_case_schema')
        identifiers.append(case['case'])
        for label, root in case['original_source_roots'].items():
            from .portable_primary import _name
            _name(label); _require('/' not in label, 'catalogue_root_label')
            _source_path(root)
        _require(type(case.get('package_files')) is dict and
                 set(case['package_files']) ==
                 {'result.json', 'bundle/bundle.json', 'bundle/primary.tar.xz'} and
                 case.get('restore_spec') == 'result.json', 'catalogue_package_schema')
        for ref in case['package_files'].values():archive.validate_reference(ref)
    _require(len(set(identifiers)) == len(identifiers), 'catalogue_duplicate_case_id')
    return data


def find_source(catalogue, source_path, *, case_id=None):
    data = load_catalogue(catalogue); source = _source_path(source_path)
    matches = []
    for case in data['cases']:
        if case_id is not None and case['case'] != case_id:continue
        for label, root_text in case['original_source_roots'].items():
            root = _source_path(root_text)
            if type(root) is not type(source) or not source.is_relative_to(root):continue
            relative = source.relative_to(root)
            matches.append((len(root.parts), case, label,
                            relative.as_posix() if relative.parts else ''))
    _require(matches, 'catalogue_source_not_indexed')
    longest = max(row[0] for row in matches)
    selected = [row for row in matches if row[0] == longest]
    _require(len(selected) == 1, 'catalogue_source_ambiguous_select_case_id')
    _, case, label, relative = selected[0]
    member = label+('/'+relative if relative else '')
    return dict(kind='TimeLearner_archived_source_location', schema_version=1,
                source_host=data.get('source_host'), original_path=source_path,
                case=case['case'], original_source_roots=case['original_source_roots'],
                package_files=case['package_files'], restore_spec='result.json',
                restored_member=member, scientific_verdict=None)


def restore_source(catalogue, source_path, output, *, archive_root=None, case_id=None,
                   maximum_expanded_bytes=8*1024**3, maximum_files=250000,
                   maximum_package_bytes=8*1024**3, restore_links=False):
    location = find_source(catalogue, source_path, case_id=case_id)
    _require(all(type(v) is int and v > 0 for v in
                 (maximum_expanded_bytes, maximum_files, maximum_package_bytes)),
             'catalogue_restore_limits')
    refs = location['package_files']
    _require(sum(r['bytes'] for r in refs.values()) <= maximum_package_bytes,
             'catalogue_package_budget')
    primary = archive._root(archive_root)
    # Validate all referenced identities before creating the output tree.
    paths = {name:archive.resolve(ref, primary) for name,ref in refs.items()}
    metadata = json.loads(paths['result.json'].read_bytes())
    _require(metadata.get('source_roots') == location['original_source_roots'],
             'catalogue_source_root_binding')
    index = json.loads(paths['bundle/bundle.json'].read_bytes())
    structured = metadata.get('structured_filesystem_links', {})
    _require(type(structured) is dict, 'catalogue_structured_link_schema')
    external_bytes = sum(row['reference']['bytes'] for row in structured.values()
                         if row.get('kind') == 'external_archive_object')
    _require(type(index.get('members')) is dict and
             len(index['members']) <= maximum_files and
             type(index.get('expanded_bytes')) is int and
             index['expanded_bytes']+external_bytes <= maximum_expanded_bytes and
             sum(r['bytes'] for r in index['members'].values()) == index['expanded_bytes'],
             'catalogue_expansion_budget')
    wanted = location['restored_member']
    _require(wanted in structured or wanted in index['members'] or any(n.startswith(wanted+'/')
             for n in index['members']), 'catalogue_member_not_recorded')
    output = Path(output).absolute()
    _require(not output.exists() and not output.is_symlink() and
             output.parent.resolve(strict=True) == output.parent and
             '.git' not in output.parts and not output.is_relative_to(primary),
             'catalogue_fresh_restore_output_outside_archive_required')
    output.mkdir()
    package = output/'package'; package.mkdir()
    for name,ref in refs.items():archive.materialize(ref, package/name, primary)
    result = restore_tree(package/'result.json', output/'expanded', restore_links=restore_links,
        archive_root=primary, maximum_external_bytes=external_bytes)
    destination = output/'expanded'/wanted
    _require(destination.exists() and destination.resolve(strict=True).is_relative_to(output),
             'catalogue_restored_member_missing')
    result = dict(kind='TimeLearner_archived_source_restoration', schema_version=1,
                  location=location, restoration=result, restored_path=str(destination),
                  source_files_deleted=0, archive_objects_modified=False,
                  scientific_verdict=None)
    write_json_record(output/'restoration.json', result, output_root=output)
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('catalogue', type=Path); parser.add_argument('source')
    parser.add_argument('--case-id'); parser.add_argument('--output', type=Path)
    parser.add_argument('--archive-root', type=Path)
    parser.add_argument('--maximum-expanded-bytes', type=int, default=8*1024**3)
    parser.add_argument('--restore-links', action='store_true')
    args = parser.parse_args(argv)
    if args.output is None:
        result = find_source(args.catalogue, args.source, case_id=args.case_id)
    else:
        result = restore_source(args.catalogue, args.source, args.output,
            archive_root=args.archive_root, case_id=args.case_id,
            maximum_expanded_bytes=args.maximum_expanded_bytes,
            restore_links=args.restore_links)
    print(json.dumps(result, ensure_ascii=False, allow_nan=False))


if __name__ == '__main__':main()
