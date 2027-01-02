"""Replay two topic 08 records across course updates at one origin. No installer or real user profile."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from playwright.sync_api import expect, sync_playwright
from browser_fig5 import serve

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'Packaging'))
import web_parts as web

WORKBOOK = 'NeuroModeler.course.v1'
AMPLITUDE = WORKBOOK + '.08.browser.unit.v2'


def previous_course(full, approved):
    """Verify .21 fragments for all sections. Only serve Portal and Course, never run old binaries."""
    parts = {'portal', 'course'}
    files = {}
    with ZipFile(full) as medium:
        raw = medium.read('layout.json')
        if sha256(raw).hexdigest() != approved:
            raise ValueError('Previous media layout mismatch')
        layout = json.loads(raw)
        for group in web.GROUPS:
            package = layout['parts'][group]
            payload = medium.read(package['path'])
            if len(payload) != package['size'] or sha256(payload).hexdigest() != package['sha256']:
                raise ValueError('Previous payload mismatch')
            with ZipFile(BytesIO(payload)) as archive:
                for path in archive.namelist():
                    if path.startswith('Portal/Content/'+group+'/'):
                        files[path.removeprefix('Portal/Content/')] = archive.read(path)
    return {path.split('/', 1)[1]: web.expand(files, raw, parts)
            for path, raw in files.items() if path.split('/')[0] in parts and not path.endswith('.part')}


def proof_report(path, browser):
    data = json.loads(path.read_bytes())
    assert data['browser'] == browser and data['status'] == 'passed'
    chapter = data['08']
    assert chapter['native']['amplitude'] == 1 and chapter['native']['matchesArchive']
    return [chapter['desktop']['proof'], chapter['proof']]


def check(args, browser, base):
    previous = previous_course(args.full, args.layout_sha256)
    old = proof_report(args.previous, args.browser)
    new = proof_report(args.current, args.browser)
    assert len({r['proofKey'] for r in old+new}) == 4
    before, errors, served = True, [], set()

    def route(request):
        req = request.request
        if req.url.startswith(base) and req.method == 'GET':
            path = req.url[len(base):] or 'index.html'
            if not before or path in ('archive/Fig5.json', 'archive/Iris2022.json'):
                request.continue_()
                return
            if path in previous:
                served.add(path)
                request.fulfill(body=previous[path], content_type=web.TYPES[Path(path).suffix]+'; charset=utf-8')
                return
        errors.append(req.url)
        request.abort()

    page = browser.new_page(locale='ru-RU', service_workers='block', viewport={'width': 360, 'height': 820})
    page.set_default_timeout(7000)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.route('**/*', route)
    q = page.locator

    def go(topic):
        page.goto(base+'#course'+('/'+topic if topic else ''))
        expect(q('#task-'+topic+'a' if topic else '#courseIndex')).to_be_visible()

    def state():
        return page.evaluate('key=>localStorage.getItem(key)', WORKBOOK)

    def receive(proof, expected):
        actual = page.evaluate("""async row => (await import('./course.js')).recordPractice(row)""", proof)
        assert actual == expected

    def verify(browser_status):
        expect(q('#coursePractice [data-skill=browser]')).to_have_attribute('data-status', browser_status)
        expect(q('#coursePractice [data-skill=desktop]')).to_have_attribute('data-status', 'verified')
        expect(q('#courseNotice')).to_be_hidden()

    def switch(legacy):
        nonlocal before
        before = legacy
        page.reload()
        expect(q('#courseBody #task-08a')).to_be_visible()

    try:
        # Keep a real draft alongside the old accepted answer.
        go('04')
        q('#answer-04a-cs').fill('2,1815')
        q('#answer-04a-ia').fill('2,522')
        q('#check-04a').click()
        expect(q('#feedback-04a')).to_have_attribute('data-ok', 'true')
        go('05')
        q('#answer-05a-changed').fill('6')
        go('08')
        for row in old:
            receive(row, True)
        verify('verified')
        original = state()
        assert 'course-model.js' in served and 'course.js' in served and 'course.json' in served
        switch(False)
        verify('recheck')
        receive(old[1], False)
        verify('recheck')
        q('#coursePractice [data-skill=browser]').screenshot(path=args.out/'before.png')
        go('')
        expect(q('#courseRecheck a')).to_have_count(2)
        expect(q('#courseProofCount')).to_contain_text('Действий в программе — 1.')
        go('05')
        expect(q('#answer-05a-changed')).to_have_value('6')
        go('04')
        expect(q('#answer-04a-cs')).to_have_value('2,1815')
        expect(q('#recheck-04a')).to_be_visible()
        expect(q('#feedback-04a')).to_have_attribute('data-ok', 'false')
        assert state() == original
        q('#answer-04a-cs').fill('2,181')
        q('#check-04a').click()
        expect(q('#feedback-04a')).to_have_attribute('data-ok', 'true')
        expect(q('#recheck-04a')).to_have_count(0)
        go('')
        expect(q('#courseRecheck a')).to_have_count(1)
        go('08')
        receive(new[1], True)
        verify('verified')
        q('#coursePractice [data-skill=browser] details summary').click()
        q('#coursePractice [data-skill=browser]').screenshot(path=args.out/'after.png')
        saved = state()
        data = json.loads(saved)
        assert data['evidence'] == [new[1], old[1], old[0]]
        assert data['attempts']['04a'][1] == json.loads(original)['attempts']['04a'][0]
        # Rollback must not lock the old reader. Write a new draft using the previous version.
        switch(True)
        verify('verified')
        assert state() == saved
        go('05')
        q('#answer-05a-changed').fill('7')
        go('08')
        switch(False)
        verify('verified')
        assert json.loads(state())['evidence'] == data['evidence']
        go('05')
        expect(q('#answer-05a-changed')).to_have_value('7')
        go('')
        expect(q('#courseRecheck')).to_have_count(0)
        expect(q('#courseProofCount')).to_contain_text('Действий в программе — 2.')
        q('#courseReset').click()
        q('#courseForget').click()
        assert state() is None and page.evaluate('k=>localStorage.getItem(k)', AMPLITUDE) is None
        assert not errors, errors
        return dict(browser=args.browser, version=browser.version, oldLayout=args.layout_sha256,
                    currentExe=sha256(args.exe.read_bytes()).hexdigest(), oldFiles=sorted(served),
                    reports=[sha256(p.read_bytes()).hexdigest() for p in (args.previous, args.current)],
                    recordSource='replayed adapter records', installer=False, rechecks=['04a', '08:browser'],
                    preserved=['08:desktop', '04a history', '05a draft'], rollbackWrite=True, reset=True)
    except Exception:
        print(errors, q('#courseBody').inner_text()[:360])
        page.screenshot(path=args.out/'failure.png')
        raise
    finally:
        page.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('exe', 'full', 'previous', 'current', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--layout-sha256', required=True)
    parser.add_argument('--browser', choices=['chromium', 'firefox'], required=True)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    with serve(args.exe.resolve(strict=True)) as origin, sync_playwright() as pw:
        app = getattr(pw, args.browser).launch(headless=True)
        try:
            result = check(args, app, origin)
        finally:
            app.close()
    (args.out/'report.json').write_text(json.dumps(result, indent=2)+'\n', encoding='utf-8')
    print(result)
