"""Install each single checkbox on its own, using real Full and loopback Lite."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
try:
    import accept_lite_parts as lite
    from accept_sections import environment, medium, verify_tree
    from layout import digest, document, measure, object_pairs, ordinary, require, sha, write_new
finally:
    sys.path.pop(0)


# Persisted bit order. Each line is a separate installation into a fresh root.
# Explicitly spell out the independent expectations including automatic roles.
PARTS = {
    'designer': 'common designer console',
    'console': 'common console',
    'examples': 'common examples profiles',
    'course': 'common services portal course',
    'publications': 'common services portal publications',
    'control': 'common services portal console profiles control',
    'compute': 'common services console profiles compute',
    'developer': 'common designer console developer',
}


def expected(index, choice):
    mask = format(1 << list(PARTS).index(choice), '08b')
    parts = set(PARTS[choice].split())
    files = {path: record for path, record in index['files'].items() if record['part'] in parts}
    projects = sorted(n for n in files if n.startswith('Bin/Configs/') and n.lower().endswith('/project.ini'))
    require(len(projects) == (340 if choice == 'examples' else 2 if 'profiles' in parts else 0),
            'Wrong project count')
    require(not any('mc0-rcn' in n.lower() for n in files), 'Repository-only files included')
    slot = digest(document(dict(choices=mask, layout=index))) + ('d' if 'developer' in parts else 'b')
    return files, dict(activation=slot, requested=choice, developer='developer' in parts,
                       installed=','.join(n for n in PARTS if n in parts), portal='portal' in parts,
                       automatic=','.join(n for n in PARTS if n in parts and n != choice),
                       files=len(files), fileBytes=sum(r['size'] for r in files.values()))


def full_case(args, index, choice, temp):
    temp.mkdir()
    options = environment(temp/'home')
    setup = args.full/index['setup']['name']
    root = temp/'app'
    files, summary = expected(index, choice)
    activation = summary['activation']
    for action in ('install', 'check', 'remove'):
        command = [setup, action, '--root', root, '--target', index['target'],
                   '--approved', args.layout_sha256, '--json']
        if action == 'install':
            command += ['--mode', 'full', '--medium', args.full, '--components', choice]
        if action != 'check':
            command.append('--yes')
        require(measure(setup)[1] == args.setup_sha256, 'Changed bootstrap')
        result = sp.run(command, stdin=sp.DEVNULL, capture_output=True, timeout=360, **options)
        write_new(args.work/(choice+'-'+action+'.out'), result.stdout)
        require(result.returncode == 0, (choice, action, result.stdout[-300:], result.stderr[-300:]))
        reply = json.loads(result.stdout, object_pairs_hook=object_pairs)
        require(reply['ok'] is True and reply['status'] == 'done' and reply['operation'] == action and
                reply['target'] == index['target'] and reply['downloadBytes'] == 0 and
                reply['mode'] == ('full' if action == 'install' else 'installed'), (choice, action))
        if action == 'remove':
            require(not root.exists(), 'Incomplete removal')
        else:
            require(reply['version'] == index['version'] and reply['pin'] == args.layout_sha256 and
                    all(reply[k] == v for k, v in summary.items()), (choice, action, summary, reply))
            require((root/'current').read_text('ascii').splitlines()[1] == activation, 'Different activation')
            verify_tree(root/'versions'/activation/'program', files)
    print('Full', choice, summary['files'], file=sys.stderr, flush=True)
    return summary


def run(args):
    index = medium(args)
    ordinary(args.scratch, True)
    ordinary(args.loopback)
    require(not args.loopback.samefile(args.full / index['setup']['name']) and
            sha(args.client_sha256) and measure(args.loopback)[1] == args.client_sha256, 'Test client required')
    require(not args.scratch.is_relative_to(args.full) and not args.work.is_relative_to(args.full),
            'Keep trial output separate')
    require(shutil.disk_usage(args.scratch).free >= 2 * 1024**3, 'Insufficient space for trials')
    args.work.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=args.scratch, prefix='nm-one-') as name:
        temp = Path(name).resolve()
        full = {c: full_case(args, index, c, temp / ('f'+str(i))) for i, c in enumerate(PARTS)}
        # Supply this test matrix to the existing HTTP and file verifier. Leave the
        # independently pinned multi-step upgrade trial and its inputs unchanged.
        original = lite.CASES
        try:
            lite.CASES = tuple(((name, parts),) for name, parts in PARTS.items())
            trial = lite.exercise(args, index, temp)
        finally:
            lite.CASES = original
        used = [s for s in trial['steps'] if not s['preview'] and s['action'] == 'install']
        require([s['choice'] for s in used] == list(PARTS), 'Incomplete Lite trial')
        for s in used:
            require(s['files'] == full[s['choice']]['files'] and s['parts'] == sorted(PARTS[s['choice']].split()),
                    'Different Lite and Full inventory')
    require(medium(args) == index and measure(args.lite)[1] == args.lite_sha256
            and measure(args.loopback)[1] == args.client_sha256, 'Changed input')
    report = dict(full=full, loopback=trial, target=index['target'], version=index['version'],
                  layout=args.layout_sha256, setup=args.setup_sha256, lite=args.lite_sha256,
                  loopbackClient=args.client_sha256, productionHttps=False, releaseAuthorized=False)
    raw = document(report)
    write_new(args.work / 'verified.json', raw)
    print(digest(raw))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for key in ('full', 'lite', 'scratch', 'loopback', 'work'):
        cli.add_argument('--' + key, type=lambda s: Path(s).resolve(), required=True)
    for key in ('layout', 'setup', 'client', 'lite'):
        cli.add_argument('--' + key + '-sha256', required=True)
    run(cli.parse_args())
