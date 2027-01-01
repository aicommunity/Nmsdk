"""Run the native setup wizard driver on verified component media in a private directory."""
import argparse
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from accept_sections import environment, medium
from layout import digest, document, measure, ordinary, require, sha, write_new
sys.path.pop(0)


def run(args):
    index = medium(args)
    ordinary(args.driver)
    ordinary(args.scratch, True)
    require(sha(args.driver_sha256) and measure(args.driver)[1] == args.driver_sha256, 'Unexpected UI driver')
    require(not args.scratch.is_relative_to(args.full) and not args.work.is_relative_to(args.full),
            'Trial overlaps the medium')
    require(measure(args.driver.parent / index['setup']['name'])[1] == args.setup_sha256,
            'Unexpected bootstrap beside UI driver')
    args.work.mkdir(mode=0o700)
    with tempfile.TemporaryDirectory(dir=args.scratch, prefix='wizard-') as name:
        home = Path(name).resolve()
        pair = home / '01'
        full = pair / 'Full'
        shutil.copytree(args.full, full)
        lite = pair / 'Lite'
        lite.mkdir()
        for leaf in ('layout.json', index['setup']['name']):
            shutil.copy2(full / leaf, lite / leaf)
        write_new(home / 'input.txt', (args.layout_sha256 + '\n').encode('ascii'))
        write_new(home / 'sentinel', b'unchanged')
        for folder in ('private', 'scratch'):
            (home / folder).mkdir(mode=0o700)
        options = environment(home / 'home')
        options['cwd'] = home
        options['env'].update(WIZARD_TEST_TARGET=index['target'], QT_QPA_PLATFORM='offscreen')
        result = sp.run([args.driver], stdin=sp.DEVNULL, capture_output=True, timeout=160, **options)
        write_new(args.work / 'wizard.out', result.stdout)
        write_new(args.work / 'wizard.err', result.stderr)
        frames = {}
        for file in sorted(home.glob('gui*.*')):
            ordinary(file)
            require(file.suffix in ('.png', '.bmp'), 'Unexpected frame type')
            frames[file.stem] = measure(file)[1]
            shutil.copy2(file, args.work / file.name)
        require(result.returncode == 0 and b'PASS components' in result.stdout, ('Wizard failed', result.returncode))
        checks = [line[3:] for line in result.stdout.decode('utf-8').splitlines() if line.startswith('ok ')]
        require((home / 'sentinel').read_bytes() == b'unchanged' and not list((home / 'private').iterdir()),
                'Changed personal file or incomplete removal')
        expected = {'gui31', 'gui32', 'gui33', 'gui34'}
        if index['version'] == '0.0.0.18':
            expected.update(('gui35', 'gui36'))
            require('live practice without designer' in checks and
                    'private control workspace retained after shutdown' in checks, 'Control-only startup')
        require(checks.count('preset checkboxes') == 5 and 'editable reading preset' in checks and
                'verify changed installation' in checks and set(frames) == expected,
                'Incomplete wizard run')
    require(medium(args) == index, 'Changed medium')
    record = dict(target=index['target'], layout=args.layout_sha256, driver=args.driver_sha256,
                  checks=checks, frames=frames, releaseAuthorized=False, attended=False)
    raw = document(record)
    write_new(args.work / 'verified.json', raw)
    print(len(checks), digest(raw))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for key in ('full', 'driver', 'scratch', 'work'):
        parser.add_argument('--' + key, type=lambda s: Path(s).resolve(), required=True)
    for key in ('layout', 'setup', 'driver'):
        parser.add_argument('--' + key + '-sha256', required=True)
    run(parser.parse_args())
