"""Verify the approved Windows and Linux examples from the six private media, offline."""
from __future__ import annotations

import argparse
from io import BytesIO
import json
from pathlib import Path
import zipfile

import component_media
import layout
from layout import digest, document, measure, ordinary, require
import standalone

DOCS = Path(__file__).resolve().parents[1] / 'Docs/ResearchPortal'
# Case-sensitive inventory (size and SHA-256 per relative path) of the audited editions.
CONTENT = 'a1c34a1a7e646181cddd121c54de881a4adc4be6db6370850f1d58b4e2b763c3'


def check_layout(index):
    files = index['files']
    layout.validate_names(files)
    result = standalone.check_examples(files)
    require(index['schema'] in (2, 3), 'Wrong schema')
    profiles = {n for n, r in files.items() if r['part'] == 'profiles'}
    require(profiles == (component_media.PROFILE_NAMES if index['schema'] == 3 else set()),
            'Wrong shared profiles')
    entries = {n: [v['size'], v['sha256']] for n, v in files.items() if n.startswith('Bin/Configs/')}
    require(digest(document(entries)) == CONTENT, 'Unexpected example data')
    return dict(**result, files=len(entries), bytes=sum(r[0] for r in entries.values()),
                contentSha256=CONTENT, profileFiles=len(profiles))


def verify_payload(index, part, data):
    row = index['parts'][part]
    require(len(data) == row['size'] and digest(data) == row['sha256'], 'Different payload ' + part)
    files = {n: v for n, v in index['files'].items() if v['part'] == part}
    with zipfile.ZipFile(BytesIO(data)) as archive:
        standalone.members(archive, files)
        for name, spec in files.items():
            require(digest(archive.read(name)) == spec['sha256'], 'Unexpected file ' + name)
    return row['sha256']


def inspect(path, pin, layout_sha, target, schema, catalog=None):
    ordinary(path)
    require(measure(path) == (pin['size'], pin['sha256']), 'Unreviewed medium')
    with zipfile.ZipFile(path) as outer:
        raw = outer.read('layout.json')
        require(digest(raw) == layout_sha, 'Unreviewed index')
        index = json.loads(raw, object_pairs_hook=layout.object_pairs)
        require(document(index) == raw and index['target'] == target and index['schema'] == schema,
                'Wrong edition')
        result = check_layout(index)
        parts = {}
        for part in ('examples', 'profiles') if schema == 3 else ('examples',):
            name = 'payload/' + part + '.zip'
            require(index['parts'][part]['path'] == name, 'Unexpected payload path')
            if catalog is None:
                data = outer.read(name)
            else:
                require(sorted(outer.namelist()) == sorted(['layout.json', index['setup']['name']]),
                        'Lite contains payloads')
                ordinary(catalog, True)
                payload = catalog / 'payload'
                ordinary(payload, True)
                source = payload / (part + '.zip')
                ordinary(source)
                require(source.stat().st_size == index['parts'][part]['size'], 'Wrong catalog payload')
                data = source.read_bytes()
            parts[part] = verify_payload(index, part, data)
    return dict(**result, target=target, version=index['version'], layoutSha256=layout_sha,
                archiveSha256=pin['sha256'], parts=parts)


def verify(windows, linux, windows_standalone, linux_standalone, catalog):
    """The two data ZIPs in the catalog are shared by both platforms. Check each Lite index independently."""
    media = layout.load(DOCS/'ModularEvidence.json')['media']
    desktop = layout.load(DOCS/'StandaloneEvidence.json')['packages']
    results = {}
    for platform, source, single in (('windows', windows, windows_standalone),
                                     ('linux', linux, linux_standalone)):
        baseline = desktop[platform]
        target = baseline['target']
        row = media[platform]['0.0.0.18']
        current = {'standalone': inspect(single, baseline['Standalone'], baseline['layoutSha256'], target, 2)}
        for name in ('Full', 'Lite'):
            current[name] = inspect(source/(name+'.zip'), row[name.lower()], row['layout'], target, 3,
                                    catalog if name == 'Lite' else None)
        require(current['Full']['parts'] == current['Lite']['parts'], 'Different Lite and Full inputs')
        results[platform] = current
    return dict(schema=1, media=results, externalDownload=False, calculation=False, releaseAuthorized=False)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for key in ('windows', 'linux', 'windows-standalone', 'linux-standalone', 'catalog'):
        parser.add_argument('--'+key, type=Path, required=True)
    print(json.dumps(verify(**vars(parser.parse_args())), indent=2, sort_keys=True))
