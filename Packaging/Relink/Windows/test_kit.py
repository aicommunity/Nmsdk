"""Small isolated tests plus optional verification of the original Windows evidence."""
import argparse
import contextlib
import io
import json
from pathlib import Path
import runpy
import sys
import tempfile
from types import SimpleNamespace
from unittest.mock import patch

HOME = Path(__file__).resolve().parent
kit = SimpleNamespace(**runpy.run_path(str(HOME / 'kit.py'), run_name='_test_kit'))
need, sha = kit.need, kit.digest


def tests(kit=kit, HOME=HOME):
    rejected = []

    def refuse(label, action):
        try:
            action()
        except (ValueError, SystemExit):
            rejected.append(label)
            return
        raise AssertionError('Expected refusal: ' + label)

    base = kit.check_inputs(kit.APPROVED, HOME)
    need(len(base['dependencies']) == {'0.0.0.7':372, '0.0.0.9':373}[kit.VERSION], 'dependency count')
    if kit.VERSION == '0.0.0.9':
        assigned = [item for group in kit.LIBRARIES.values() for item in group]
        expected = [n[4:] for n in base['dependencies'] if n.startswith('lib/')]
        need(len(assigned)==len(set(assigned))==34 and sorted(assigned)==sorted(expected),
             'incomplete library providers')
        need((base['producer']['msvc'], base['msvc']) == ('14.44.35207','14.52.37025'),
             'different producer or consumer')
    with patch.object(sys, 'argv', ['kit.py', 'verify', '--approved', kit.APPROVED,
                                   '--vc', str(HOME), '--sdk', str(HOME), '--kit', str(HOME)]):
        with contextlib.redirect_stderr(io.StringIO()):
            refuse('missing-local-test', kit.command)
    refuse('wrong-pin', lambda: kit.check_inputs('0' * 64, HOME))
    with tempfile.TemporaryDirectory(prefix='example-', dir=Path.cwd()) as name:
        work = Path(name)
        specimen = work / 'minimal'
        specimen.mkdir()
        (specimen / 'recipe.json').write_bytes((HOME / 'recipe.json').read_bytes() + b' ')
        (specimen / 'rebuild.py').write_bytes((HOME / 'rebuild.py').read_bytes())
        refuse('changed-recipe', lambda: kit.check_inputs(kit.APPROVED, specimen))
        (specimen / 'recipe.json').write_bytes((HOME / 'recipe.json').read_bytes())
        (specimen / 'rebuild.py').write_bytes(b'raise RuntimeError("must not execute")\n')
        refuse('changed-script', lambda: kit.check_inputs(kit.APPROVED, specimen))
        (specimen / 'build.ninja').write_bytes(b'invalid')
        refuse('changed-build', lambda: kit.objects(specimen, base))
        refuse('changed-medium', lambda: kit.payload(SimpleNamespace(full=specimen / 'recipe.json'), base))
        files = {'source/example.txt': b'test only', 'recipe.json': specimen / 'recipe.json'}
        hashes = {k: sha(v) for k, v in files.items()}
        destination = work / 'Test kit'
        kit.stage(destination, files, hashes)
        refuse('existing', lambda: kit.stage(destination, files, hashes))
        moved = work / 'Moved kit'
        destination.rename(moved)
        need(not destination.exists() and all(sha(moved / k) == h for k, h in hashes.items()), 'movement')
        refuse('byte-change', lambda: kit.stage(destination, {**files, 'source/example.txt': b'Test only'}, hashes))
        refuse('outside', lambda: kit.stage(destination, {'../stray.txt': b'bytes'}, {}))
        need(not destination.exists() and not (work / 'stray.txt').exists(), 'unexpected output')
    need(len(rejected) == 9, 'negative count')
    return {'refused': rejected, 'tinyCopyAndMove': True}


def evidence(control, changed, report, *, kit=kit, HOME=HOME):
    # These three pins identify the existing experiment. They are not acceptance
    # criteria for a future build, whose PE timestamps and paths may be different.
    expected = ('b2750d00e000f706b40386dec1a82f7e49458ae41ca9b0486f73bfdf7b986004',
                'cb5b1502933d9a332c70f4d96a3978cbcd2c75cd166b3c3e5afa64beeadb707b',
                '25d258b21ab7cb24995cd9bfcc960e20f27c218865a329d381b86f5513243d6b')
    if kit.VERSION == '0.0.0.9':
        expected = ('577161a930fe949f68ec99d776a528df4e3e22cf42b9ea94106d5460e795691b',
                    '666fd98a2875a8c085d2a64231b4fc6a32b15ff5fccd7e7befeae4e15d5d695c',
                    '3c06a112c2de5363ef624bcf6088becd3968ebfdfd6fa19e6ddb221c25c8abc1')
    recipe = kit.check_inputs(kit.APPROVED, HOME)
    need(sha(report / 'runtime.json') == expected[2], 'runtime report')
    runtime = json.loads((report / 'runtime.json').read_bytes())
    runs = runtime['runs']
    need(len(runs) == 11 and runtime['desktopClosed'] and runtime['offscreen'], 'test desktop')
    for key, row in runs.items():
        need(sha(report / (key + '.log')) == row['logSha256'] and row['exit'] == int(key == 'standard'),
             'runtime log')
    need(runs['standard']['missing'] == 'NCoursePulse', 'standard acceptance')
    versions = ('control', 'half')
    for i, folder in enumerate((control, changed)):
        need(sha(folder / 'result.json') == expected[i], 'build report')
        data = json.loads((folder / 'result.json').read_bytes())
        need(data['approved'] == kit.APPROVED and data['layout'] == kit.LAYOUT and data['release'] == kit.VERSION,
             'build identity')
        for filename, pin in data['sources'].items():
            need(sha(folder / 'source' / filename) == pin, 'changed source')
            if not i or filename != 'NCoursePulse.h':
                need(recipe['dependencies']['course/' + filename] == pin, 'other change')
        for app, target in recipe['targets'].items():
            out = folder / 'build' / app
            product = folder / 'runtime' / (app + '.exe')
            comp = data['builds'][app]['compile']
            link = data['builds'][app]['link']
            need(comp['exit'] == link['exit'] == 0 and sha(product) == link['binarySha256']
                 and sha(out / 'Factory.cpp.obj') == comp['objectSha256']
                 and sha(out / 'factory.deps.json') == comp['dependencySha256']
                 and sha(out / 'resolved.rsp') == link['resolvedSha256']
                 and sha(out / 'link.log') == link['logSha256'] and sha(out / 'cl.log') == comp['logSha256'],
                 'changed compilation evidence')
            need(comp['kitIncludes'] == 108 + (app == 'NeuroModeler') and link['inputs'] == len(target['inputs'])
                 and link['implicitLibraries'] == 5, 'dependency counts')
            used = [run['binary'] for name, run in runs.items() if name.startswith(versions[i] + '-') and run['app'] == app]
            need(used == [sha(product)] * (3 if app == 'NeuroModelerConsole' else 1), 'binary identity')
        registry = runs[versions[i] + '-registry']
        need((registry['classes'], registry['guide'], registry['bindings']) == (325, 324, 9648), 'registration')
        for stage in ('save', 'console', 'gui'):
            case = versions[i] + '-' + stage
            trace = report / (case + '.txt')
            need(sha(trace) == runs[case]['traceSha256'], 'trace')
            readings = [list(map(float, s.replace(',', '.').split())) for s in trace.read_text('ascii').splitlines() if s.strip()]
            amplitude = .375 if i else .75
            need(readings == [[n, n / 1000, amplitude if n % 8 in {2, 3, 4} else 0] for n in range(24)], 'samples')
    original = (control / 'source/NCoursePulse.h').read_bytes()
    need(original.count(b'Output(0, 0) = output;') == 1 and
         original.replace(b'Output(0, 0) = output;', b'Output(0, 0) = 0.5 * output;') ==
         (changed / 'source/NCoursePulse.h').read_bytes(), 'method')
    return {'existingBuilds': 6, 'existingProcesses': 11, 'checkedSamples': 144, 'runtimeSha256': expected[2]}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--local-test', action='store_true', required=True)
    parser.add_argument('--profile', choices=('07','09'), default='07')
    parser.add_argument('--evidence', nargs=3, metavar=('CONTROL', 'CHANGED', 'REPORT'), type=kit.local)
    args = parser.parse_args()
    folder = HOME if args.profile == '07' else HOME.parent/'Windows09'
    setup = runpy.run_path(str(folder/'preflight.py'), run_name='_test_preflight')
    pin = kit.APPROVED if args.profile == '07' else 'c2c458e6d0d01de6bd33d1b31a6ec1151265d6fe5b417547446dac9a11ea2fa8'
    setup['checked_inputs'](folder, pin)
    selected = SimpleNamespace(**runpy.run_path(str(folder/'kit.py'), run_name='_selected_kit'))
    result = tests(selected,folder)
    if args.evidence:
        result.update(evidence(*args.evidence, kit=selected, HOME=folder))
    print(json.dumps(dict(**result, localTestOnly=True, productExecuted=False), sort_keys=True))
