"""Check the course-only payload with the real local archive endpoints, without an installation."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from playwright.sync_api import expect, sync_playwright
from browser_fig5 import serve

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'Packaging'))
import test_web_parts as parts


def cells(box):
    return box.locator('tbody tr').evaluate_all(
        'rows => rows.map(row => [...row.cells].map(cell => cell.innerText))')


def fits(box):
    assert box.evaluate("""box => box.scrollWidth <= box.clientWidth + 1 &&
        [...box.querySelectorAll('select,table')].every(e => {
          const r=e.getBoundingClientRect();
          return r.left >= -1 && r.right <= innerWidth+1;
        })""")


def inspect_pairs(page, records, out):
    q = page.locator
    box = q('#courseIrisPairs')
    box.locator('summary').click()
    for width in (320, 1360):
        page.set_viewport_size({'width': width, 'height': 920})
        for a, b in ((4, 5), (11, 14)):
            q('#courseStages').select_option(label=f'{a} и {b}')
            assert box.locator('thead th').all_text_contents() == ['№', 'Цель', f'Этап {a}', f'Этап {b}']
            for n in (a, b):
                row = records[n-1]
                expect(box.locator('[role=status]')).to_contain_text(
                    f"Этап {n}. D₁ = {row['D'][0]}, S₁ = {row['S'][0]}.")
            for lo in range(0, 150, 10):
                q('#courseObjects').select_option(index=lo//10)
                assert cells(box) == [[str(k+1), str(int(50 <= k < 100)),
                                       records[a-1]['bits'][k], records[b-1]['bits'][k]]
                                      for k in range(lo, lo+10)]
                fits(box)
                if a == 4 and lo == 50:
                    box.screenshot(path=out / f'iris-{width}.png')
        expect(q('[id^="review-05"]:visible')).to_have_count(0)
        expect(q('#coursePractice [data-status="verified"]')).to_have_count(0)
    for name, value in {'changed': '6', 'fixed': '3', 'length': '1'}.items():
        q('#answer-05a-'+name).fill(value)
    q('#check-05a').click()
    expect(q('#feedback-05a')).to_have_attribute('data-ok', 'true')


def exercise(browser, url, files, out):
    enabled = {'portal', 'course'}
    docs = {}
    for name, raw in files.items():
        group, path = name.split('/', 1)
        if group in enabled and not path.endswith('.part'):
            docs[path] = parts.web.expand(files, raw, enabled)
    errors, requests = [], []
    reference = json.loads((ROOT / 'App/ResearchPortal/data/Iris2022.json').read_bytes())

    def route(r):
        req = r.request
        if req.method == 'GET' and req.url.startswith(url):
            name = req.url[len(url):] or 'index.html'
            requests.append(name)
            if name in docs:
                r.fulfill(body=docs[name], content_type=parts.web.TYPES[Path(name).suffix]+'; charset=utf-8')
                return
            if name == 'archive/Fig5.json':
                r.continue_()
                return
            if name == 'archive/Iris2022.json':
                response = r.fetch()
                data = response.json()
                assert data == reference
                if requests.count(name) == 1:
                    # Same class, opposite answers. Both error totals are preserved.
                    row = data['authorRecords'][3]
                    bits = list(row['bits'])
                    i, j = (bits.index(bit, 50, 100) for bit in '01')
                    bits[i], bits[j] = bits[j], bits[i]
                    row['bits'] = ''.join(bits)
                    r.fulfill(json=data)
                else:
                    r.fulfill(response=response)
                return
        errors.append(req.url)
        r.abort()

    page = browser.new_page(locale='ru-RU', service_workers='block', viewport={'width': 320, 'height': 920})
    page.route('**/*', route)
    page.set_default_timeout(6000)
    page.on('pageerror', lambda e: errors.append(str(e)))
    q = page.locator
    try:
        page.goto(url+'#course/05')
        expect(q('#courseBody .cr-example')).to_contain_text('Иллюстрация недоступна')
        expect(q('#courseIrisPairs')).to_have_count(0)
        expect(q('#coursePractice [data-status="verified"]')).to_have_count(0)
        page.goto(url+'#course/04')
        expect(q('#courseBody a[href^="#research"]')).to_have_count(0)
        box = q('#courseMarkers')
        box.locator('summary').click()
        rows = cells(box)
        assert [row[:2] for row in rows] == [['CSNM · 817', '102,125'], ['IaF · 820', '102,5']], rows
        assert [float(row[2].replace(',', '.')) for row in rows] == [0.055594, 0.02247], rows
        fits(box)
        box.screenshot(path=out / 'fig5-320.png')
        q('#answer-04a-ia').fill('2,522')
        for answer, ok in [('2,1815', 'false'), ('2,181', 'true')]:
            q('#answer-04a-cs').fill(answer)
            q('#check-04a').click()
            expect(q('#feedback-04a')).to_have_attribute('data-ok', ok)
        page.goto(url+'#course/05')
        inspect_pairs(page, reference['authorRecords'], out)
        expect(q('#courseBody a[href^="#research"]')).to_have_count(0)
        assert requests.count('archive/Iris2022.json') == 2 and 'research.js' not in requests, requests
        assert not errors, errors
        return dict(parts=sorted(enabled), installer=False, markers=rows, pairsPerWidth=300,
                    widths=[320, 1360], sameClassSwapRejected=True, retryPassed=True,
                    errors=errors, requests=sorted(set(requests)), header=sha256(parts.web.header(files)).hexdigest())
    except Exception:
        print(errors, page.locator('#courseBody').inner_text()[:350])
        page.screenshot(path=out / 'failure.png')
        raise
    finally:
        page.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', required=True, type=Path)
    parser.add_argument('--browser', choices=['chromium', 'firefox'], required=True)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    cls = parts.PortalParts
    try:
        cls.setUpClass()
        with serve(args.exe.resolve(strict=True)) as origin, sync_playwright() as pw:
            app = getattr(pw, args.browser).launch(headless=True)
            try:
                result = exercise(app, origin, cls.files, args.out)
                result.update(browser=args.browser, version=app.version)
            finally:
                app.close()
    finally:
        cls.doClassCleanups()
    (args.out / 'report.json').write_text(json.dumps(result, indent=2, ensure_ascii=False)+'\n', encoding='utf-8')
    print(result)
