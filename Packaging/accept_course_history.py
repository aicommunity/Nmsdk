"""Verify course records with real releases and a disposable Chromium profile. Never use a user's profile."""
import argparse
import os
from pathlib import Path
import subprocess as sp
import time
from types import SimpleNamespace

import accept_edition_transfer as transfer
import accept_sections as sections
from layout import digest, document, load, measure, ordinary, require, write_new

HERE = Path(__file__).resolve().parent
ORIGIN = 'http://127.0.0.1:18724/'


def publications(source):
    index = source.index
    wrapped = document(dict(choices='00010000', layout=index))
    files = {k: v for k, v in index['files'].items() if v['part'] in ('common', 'services', 'portal', 'publications')}
    return SimpleNamespace(source=source, version=index['version'], files=files, requested='publications',
                           developer=False, wrapped=wrapped, slot=digest(wrapped)+'b')


def trial(args):
    platform = transfer.PLATFORM
    pin = load(args.proof/'StandaloneEvidence.json')['packages'][platform]['sourceLayoutSha256']
    current = load(args.proof/'ModularEvidence.json')['media'][platform]['0.0.0.18']['layout']
    old = transfer.media(args.previous, 1, pin)
    new = transfer.media(args.full, 3, current)
    first, upgraded, reading = (transfer.selection(old), transfer.selection(new, transfer.BASE), publications(new))
    work = args.work
    require(all(p.is_absolute() and p == p.resolve() for p in (work, args.pw, args.browsers)),
            'Use absolute paths to a new folder and local tools')
    node = args.pw/('node'+sections.SUFFIX)
    ordinary(node)
    ordinary(args.pw/'package', True)
    ordinary(args.browsers, True)
    ordinary(work.parent, True)
    work.mkdir(mode=0o700)
    options = sections.environment(work/'home')
    options['env'].update(PLAYWRIGHT_BROWSERS_PATH=str(args.browsers), PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD='1')
    root, data, logs = work/'app', work/'data', work/'logs'
    logs.mkdir()
    trust = ['--target', transfer.TARGET, '--approved', old.pin, '--approved', new.pin]
    result = dict(target=transfer.TARGET, old=old.pin, new=new.pin, commands=[], states=[], cleanSystem=False,
                  releaseAuthorized=False, independentReview=False, node=measure(node)[1],
                  driver=measure(HERE/'course_history.cjs')[1])

    def setup(label, action, provider, requested='', busy=False):
        require(measure(provider.tool)[1] == provider.stamp, 'Bootstrap changed')
        cmd = [provider.tool, action, '--root', root, *trust, '--json', '--yes']
        if action in ('install', 'update', 'change'):
            cmd.extend(['--mode', 'full', '--medium', provider.folder])
        if requested:
            cmd.extend(['--components', requested])
        run = sp.run(cmd, **options, capture_output=True, stdin=sp.DEVNULL, timeout=150)
        print(label, action, run.returncode, flush=True)
        write_new(logs/(label+'.out'), run.stdout)
        write_new(logs/(label+'.err'), run.stderr)
        receipt = load(logs/(label+'.out'))
        if busy:
            require(run.returncode == 75 and receipt['ok'] is False and receipt['error'] == 'busy', 'Not busy')
        else:
            require(run.returncode == 0 and receipt['ok'] is True and receipt['status'] == 'done'
                    and receipt['operation'] == action and receipt['target'] == transfer.TARGET
                    and receipt['downloadBytes'] == 0, 'Setup failed')
        result['commands'].append(dict(step=label, operation=action, code=run.returncode, receipt=digest(run.stdout)))
        return receipt

    def browser(label, state, slots):
        cmd = [state.source.tool, '--launch', '--root', root, '--data', data, *trust, '--edition', 'base']
        if state.requested:
            cmd.extend(['--activation', state.slot])
        cmd.extend(['portal', '--', '--port', '18724'])
        with sections.session(cmd, options, logs/(label+'-portal.err')) as url:
            require(url == ORIGIN, 'Different course origin')
            runtime = data/'Runtime'/state.slot
            require(measure(runtime/sections.PORTAL)[1] == state.files[sections.PORTAL]['sha256'], 'Wrong portal')
            driver = [node, HERE/'course_history.cjs', args.pw/'package', work, label]
            with (logs/(label+'-browser.log')).open('xb') as log, sp.Popen(
                    driver, **options, stdin=sp.DEVNULL, stdout=log, stderr=sp.STDOUT) as proc:
                try:
                    if label == '01':
                        limit = time.monotonic()+120
                        while not (logs/'opened.json').exists() and proc.poll() is None and time.monotonic()<limit:
                            time.sleep(.1)
                        require(proc.poll() is None and (logs/'opened.json').is_file(), 'No active browser')
                        before = (root/'current').read_bytes()
                        setup('01-busy', 'update', new, busy=True)
                        require(before == (root/'current').read_bytes() and proc.poll() is None, 'State changed')
                        write_new(logs/'busy.ok', b'unchanged\n')
                    require(proc.wait(timeout=150) == 0, 'Course history check failed, see '+str(logs))
                finally:
                    if proc.poll() is None:
                        proc.terminate()
                        proc.wait(timeout=30)
        item = load(logs/(label+'-browser.json'))
        require(item['step'] == label and item['origin']+'/' == ORIGIN and item['count'] == 2 and
                not item['errors'] and item['course'] == (label != '05'), 'Incorrect browser state')
        if label == '01':
            require(item['unsavedWhileBusy'] and item['reload'], 'Missing open tab evidence')
        elif label == '05':
            require(item['disabledStatus'] == 404, 'Course was not disabled')
        item.update(current=transfer.history(root, slots), slot=state.slot, screen=measure(logs/(label+'.png'))[1])
        result['states'].append(item)

    def remove(label, slots):
        before = transfer.documents(data)
        receipt = setup(label, 'remove', new)
        require(not root.exists() and not receipt['folderRemains'] and not receipt['retained'] and
                receipt['removed'] == sum(len(s.files) for s in slots) and transfer.documents(data) == before,
                'User folder changed at removal')

    sequence = [('01', 'install', [first]), ('02', 'update', [upgraded, first]),
                ('03', 'rollback', [first, upgraded]), ('04', 'update', [upgraded, first]),
                ('05', 'change', [reading, upgraded, first]), ('06', 'rollback', [upgraded, reading, first]),
                ('07', 'install', [upgraded])]
    for label, action, order in sequence:
        state = order[0]
        request = state.requested if action in ('install', 'change') else ''
        change = setup(label, action, old if label == '01' else new, request)
        transfer.match(change, state)
        browser(label, state, order)
        if label in ('06', '07'):
            remove(label+'-remove', order)
    require(len({s['value'] for s in result['states']}) == 1, 'Local course record changed')
    write_new(logs/'report.json', document(result))
    print(digest(document(result)), flush=True)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in ('previous', 'full', 'proof', 'work', 'pw', 'browsers'):
        cli.add_argument('--'+field, type=Path, required=True)
    trial(cli.parse_args())
