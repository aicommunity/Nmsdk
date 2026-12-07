"""Classify retained source without deleting it; launcher owns resource admission."""
from pathlib import Path
import base64
import gzip
import hashlib
import json


def run(spec):
    from Scripts.StructTrain.TimeLearner.external_archive import _native_path
    output = Path(spec['output']).resolve(strict=True)
    known = set(gzip.decompress(base64.b64decode(spec['published_git_ids_gzip'])).decode('ascii').splitlines())
    preserved = set(spec['preserved_sources'])
    bank = output / 'sources'
    bank.mkdir(exist_ok=False)
    seen = set()
    rows = []
    stored = 0
    for row in spec['rows']:
        if row['reason'] != 'source_not_published_by_retirement' or row['original'] in seen:
            continue
        seen.add(row['original'])
        path = _native_path(Path(row['original']), long_descendants=True)
        if not path.is_file() or path.is_symlink():
            rows.append(dict(**row, classification='missing_or_nonregular'))
            continue
        before = path.stat()
        raw = path.read_bytes()
        after = path.stat()
        if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino):
            raise RuntimeError('source changed during read: ' + row['original'])
        digest = hashlib.sha256(raw).hexdigest()
        blob = lambda b: hashlib.sha1(b'blob ' + str(len(b)).encode() + b'\0' + b).hexdigest()
        oid, normalized = blob(raw), blob(raw.replace(b'\r\n', b'\n'))
        parts = [s.lower() for s in row['original'].replace('\\', '/').split('/')]
        vendor = any(s in {'site-packages', 'dist-packages', 'venvs', 'vcpkg', 'downloads',
                          'thirdparty', 'third_party', 'node_modules', 'runtime-libs', 'plot-libs'}
                     or s.startswith('pkg-') for s in parts)
        generated = any(s in {'cmakefiles', 'autogen'} or s.endswith('_autogen') for s in parts)
        if digest in preserved:
            classification = 'published_source_history'
        elif oid in known or normalized in known:
            classification = 'published_git_blob'
        elif vendor:
            classification = 'archived_third_party'
        elif generated:
            classification = 'archived_generated_build_source'
        else:
            classification = 'unpublished_project_source'
            destination = bank / (digest + path.suffix.lower())
            if not destination.exists():
                stored += len(raw)
                if stored > 128 * 1024**2:
                    raise RuntimeError('source bank budget exceeded')
                destination.write_bytes(raw)
        rows.append(dict(**row, classification=classification, sha256=digest, bytes=len(raw),
                         published_blob=oid if oid in known else normalized if normalized in known else None))
    counts = {}
    for row in rows:
        counts[row['classification']] = counts.get(row['classification'], 0) + 1
    (output / 'source-audit.json').write_text(json.dumps(dict(host=spec['host'], rows=rows),
                                                        ensure_ascii=False), encoding='utf-8')
    result = dict(host=spec['host'], classifications=counts, source_bank_bytes=stored,
                  source_files_modified=False, source_files_deleted=0)
    (output / 'result.json').write_text(json.dumps(result), encoding='utf-8')
    return result
