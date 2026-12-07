"""Copy a declared report and its local link closure to a fresh DATA cache.

Figures alone are insufficient: their HTML also links recorded observations.
This operation never renders, scores, executes a model or changes a source.
"""
from __future__ import annotations

import argparse
import hashlib
from html.parser import HTMLParser
import json
import os
from pathlib import Path, PurePosixPath
import time
from urllib.parse import unquote, urlsplit

from .generated_metadata import write_json_record
from .native_evidence import load, require
from .runtime import file_record


DATA_ID = '53aa6baa-14da-4688-b16c-7bbd52b8dae3'


def _alias(path):
    return path.is_symlink() or getattr(path, 'is_junction', lambda: False)()


def _relative(value):
    require(type(value) is str and value and '\\' not in value and
            not PurePosixPath(value).is_absolute() and
            all(p not in ('', '.', '..') for p in value.split('/')),
            'cache_relative_file_required')
    return value


def _source(root, name):
    path = root/_relative(name)
    require(not any(_alias(p) for p in (path, *path.parents)) and
            path.is_file() and path.resolve(strict=True).is_relative_to(root),
            'cache_source_missing_or_alias:'+name)
    return path


class _Links(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links = []

    def handle_starttag(self, tag, attrs):
        for key, value in attrs:
            if value is not None and (key == 'src' or key == 'href'):
                self.links.append(value)


def collect(source_root, entries, indexes):
    """Return exact file records, including local HTML href/src targets."""
    root = Path(source_root)
    require(root.is_absolute(), 'cache_absolute_source_required')
    require(root.resolve(strict=True) == root and root.is_dir() and
            not any(_alias(p) for p in (root, *root.parents)), 'cache_source_root_alias')
    require(type(entries) is list and type(indexes) is list and entries and indexes and
            all(type(n) is str for n in entries+indexes) and
            len(entries) == len(set(entries)) and len(indexes) == len(set(indexes)),
            'cache_file_and_index_lists_required')
    names = {_relative(name) for name in entries}
    pending = [_relative(name) for name in indexes]
    require(set(pending).issubset(names), 'cache_index_not_declared')
    checked, local_links, external_links = set(), [], []
    while pending:
        name = pending.pop()
        if name in checked:
            continue
        path = _source(root, name)
        require(path.stat().st_size <= 16*1024**2, 'cache_html_size_limit')
        parser = _Links();parser.feed(path.read_text(encoding='utf8'));parser.close()
        checked.add(name)
        for link in parser.links:
            parsed = urlsplit(link)
            if parsed.scheme in ('http', 'https'):
                external_links.append(dict(index=name, href=link));continue
            require(not parsed.scheme and not parsed.netloc and
                    '\\' not in unquote(parsed.path), 'cache_local_link_protocol')
            if not parsed.path:
                continue  # An in-document anchor adds no file to the closure.
            relative = unquote(parsed.path)
            require(not PurePosixPath(relative).is_absolute(), 'cache_absolute_local_link')
            candidate = path.parent/relative
            require(not any(_alias(p) for p in (candidate, *candidate.parents)),
                    'cache_link_alias')
            target = candidate.resolve(strict=True)
            require(target.is_relative_to(root) and target.is_file(), 'cache_link_outside_root')
            target_name = target.relative_to(root).as_posix()
            _source(root, target_name)
            names.add(target_name)
            local_links.append(dict(index=name, href=link, file=target_name))
            if target.suffix.lower() in ('.html', '.htm'):
                pending.append(target_name)
        require(len(names) <= 10000 and len(local_links) <= 100000,
                'cache_link_closure_limit')
    records = {name:file_record(_source(root, name)) for name in sorted(names)}
    return dict(files=records, indexes=sorted(checked), local_links=local_links,
                external_links_not_fetched=external_links)


def _copied_bytes(path, expected):
    require(not any(_alias(p) for p in (path, *path.parents)), 'cache_destination_alias')
    digest = hashlib.sha256();size = 0
    with path.open('rb') as stream:
        while size <= expected['size']:
            block = stream.read(min(1024**2, expected['size']+1-size))
            if not block:
                break
            size += len(block);digest.update(block)
    require(size == expected['size'] and digest.hexdigest() == expected['sha256'],
            'cache_copied_bytes_changed')


def _copy_new(source, destination, expected, *, attempts=6, pause_seconds=2):
    """Only a file exclusively created here may wait for fresh CIFS attributes."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    require(not any(_alias(p) for p in (destination, *destination.parents)), 'cache_destination_alias')
    digest = hashlib.sha256();size = 0
    with source.open('rb') as original, destination.open('xb') as copied:
        for block in iter(lambda: original.read(1024**2), b''):
            digest.update(block);size += len(block);copied.write(block)
        copied.flush();os.fsync(copied.fileno())
    require(size == expected['size'] and digest.hexdigest() == expected['sha256'] and
            file_record(source) == expected, 'cache_source_changed_during_copy')
    for attempt in range(attempts):
        _copied_bytes(destination, expected)
        try:
            actual = file_record(destination)
        except RuntimeError as error:
            _copied_bytes(destination, expected)
            if str(error) != 'file changed during provenance capture: '+str(destination.resolve(strict=True)):
                raise
            if attempt+1 == attempts:
                raise
            time.sleep(pause_seconds);continue
        require(actual['size'] == size and actual['sha256'] == expected['sha256'],
                'cache_copied_bytes_changed')
        _copied_bytes(destination, expected)
        return actual
    raise RuntimeError('cache_new_file_not_settled')


def publish(source_root, destination, data_root, *, entries, indexes, maximum_bytes):
    root = Path(source_root);destination = Path(destination);storage = Path(data_root)
    require(all(p.is_absolute() for p in (root, destination, storage)), 'cache_absolute_roots_required')
    require(storage.resolve(strict=True) == storage and
            load(storage/'data.root.json')['storage_id'] == DATA_ID, 'cache_DATA_identity')
    require(destination.is_relative_to(storage/'cache/timelearner') and
            destination != storage/'cache/timelearner' and not destination.exists() and
            not any(_alias(p) for p in (destination, *destination.parents)) and
            not destination.is_relative_to(root) and not root.is_relative_to(destination),
            'cache_new_disjoint_destination_required')
    require(type(maximum_bytes) is int and 0 < maximum_bytes <= 4*1024**3,
            'cache_byte_budget_required')
    plan = collect(root, entries, indexes)
    total = sum(r['size'] for r in plan['files'].values())
    require(total <= maximum_bytes, 'cache_link_closure_byte_budget')
    destination.mkdir(parents=True)
    copied = {name:_copy_new(_source(root, name), destination/name, record)
              for name,record in plan['files'].items()}
    for _ in range(2):
        for name,record in copied.items():
            require(file_record(destination/name) == record, 'cache_destination_changed')
        require(all(file_record(_source(root, n)) == r for n,r in plan['files'].items()),
                'cache_source_changed')
    verified = collect(destination, list(plan['files']), indexes)
    require(verified['local_links'] == plan['local_links'], 'cache_link_resolution_changed')
    receipt = dict(kind='timelearner_link_complete_report_cache', schema_version=1,
        data_storage_id=DATA_ID, files={n:dict(bytes=r['size'],sha256=r['sha256'])
                                      for n,r in copied.items()}, expanded_bytes=total,
        indexes=plan['indexes'], local_links=plan['local_links'],
        external_links_not_fetched=plan['external_links_not_fetched'],
        source_root=str(root), full_destination_read_passes=2, all_local_file_links_resolve=True,
        visual_QA_complete=False, new_native_model_calls=0, scientific_verdict=None)
    return write_json_record(destination/'cache.json', receipt, output_root=destination)['file']


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--request', type=Path, required=True)
    args = parser.parse_args(argv);q = load(args.request)
    require(set(q) == {'source_root','destination','data_root','entries','indexes','maximum_bytes'},
            'cache_request_schema')
    print(json.dumps(publish(**q)))


if __name__ == '__main__':
    main()
