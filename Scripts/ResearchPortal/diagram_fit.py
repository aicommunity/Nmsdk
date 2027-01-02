"""Exercise the actual Qt Designer on two private copies and restore in a fresh process."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import tempfile


def check(ok, why):
    if not ok:
        raise RuntimeError(why)


def fingerprints(project):
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in project.iterdir() if f.is_file()}


def exercise(driver, project, out=None, watch=None):
    original = fingerprints(project)
    check(len(original) == 5 and 'project.ini' in original, 'use an unchanged five-file Fig5 fixture')
    if out:
        out.mkdir(parents=True, exist_ok=False)
    results = {}
    with tempfile.TemporaryDirectory(prefix='nm-fit-') as name:
        work = Path(name).resolve()
        (work / 'diagram-fit-private').touch(exist_ok=False)
        exe = work / driver.name
        shutil.copy2(driver, exe)
        env = dict(os.environ, QT_QPA_PLATFORM='offscreen', QT_SCALE_FACTOR='1',
                   NMSDK_LLM_ENABLE='0', NMSDK_PORTAL_TEST_HOME=str(work),
                   NMSDK_PORTAL_INSTANCES=str(work / 'instances'))
        for key in ('TEMP', 'TMP', 'TMPDIR', 'HOME', 'USERPROFILE', 'LOCALAPPDATA', 'APPDATA',
                    'XDG_CONFIG_HOME', 'XDG_DATA_HOME', 'XDG_RUNTIME_DIR', 'XDG_CACHE_HOME'):
            env[key] = str(work)
        path = 'PATH' if os.name == 'nt' else 'LD_LIBRARY_PATH'
        env[path] = os.pathsep.join(filter(None, (str(driver.parent), env.get(path))))
        env.pop('RDK_LOG_JSON_PATH', None)
        if watch:
            env['NMSDK_TRAINING_LANGUAGE'] = watch
        for action in (('watch',) if watch else ('patched', 'repeat')):
            proc = subprocess.run([exe, action, project], env=env, cwd=work, timeout=60,
                                  stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                  stderr=subprocess.PIPE, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            if out:
                (out / (action + '.log')).write_bytes(proc.stdout + proc.stderr)
                if action == 'patched' and (work / 'initial.png').exists():
                    shutil.copyfile(work / 'initial.png', out / 'initial.png')
            check(proc.returncode == 0, (action, proc.returncode, proc.stderr[-1000:]))
            if action == 'watch':
                check(('WATCH NAVIGATION ' + watch).encode() in proc.stdout.splitlines(), 'missing navigation result')
                check(fingerprints(work / 'local/Configs/A/Fig5') == original, 'model changed after Watch')
                continue
            rows = [json.loads(line) for line in proc.stdout.splitlines() if line.startswith(b'{"') and b'"zoom":' in line]
            check(len(rows) == (15 if action == 'patched' else 2), 'incomplete ' + action)
            for row in rows:
                check(row['name'] not in results and len(row['nodes']) == 4, 'duplicate or incomplete observation')
                results[row['name']] = row
            for key in ('A', 'B'):
                check(fingerprints(work / 'local/Configs' / key / 'Fig5') == original, 'model changed in ' + key)
        check(fingerprints(project) == original, 'fixture changed')
    if watch:
        return {'offscreen': True, 'processes': 1, 'files': original, 'watch': watch}
    for key in ('initial_small', 'initial', 'wide', 'back', 'other_project', 'fit_shortcut', 'too_large', 'too_small'):
        row = results[key]
        for x, y, w, h in row['nodes'].values():
            check(0 <= x < x + w <= row['width'] and 0 <= y < y + h <= row['height'], key)
    for previous, current in [('manual', 'new_process_a'), ('b_scroll_only', 'new_process_b')]:
        a, b = results[previous], results[current]
        check(abs(a['zoom'] - b['zoom']) < 1.e-6, 'scale drift ' + current)
        for axis in ('x', 'y'):
            check(abs(a[axis] - b[axis]) * a['zoom'] <= 2.1, 'position drift ' + current)
    return {'offscreen': True, 'processes': 2, 'files': original, 'observations': results}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--driver', type=Path, required=True)
    parser.add_argument('--project', type=Path, required=True)
    parser.add_argument('--out', type=Path)
    parser.add_argument('--watch', choices=('ru', 'en'))
    args = parser.parse_args()
    report = exercise(args.driver.resolve(strict=True), args.project.resolve(strict=True), args.out, args.watch)
    if args.out:
        (args.out / 'report.json').write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
    print(json.dumps(report, separators=(',', ':')))


if __name__ == '__main__':
    main()
