"""Verify the read-only Iris input comparison against project files, using the C++ portal."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from urllib.parse import urlsplit

from playwright.sync_api import expect, sync_playwright

from browser_fig5 import check, serve
from test_iris_pairs import PORTAL, witness


def exercise(engine, url, output):
    archive = (PORTAL/'data/Iris2022.json').read_bytes()
    stages = json.loads(archive)
    expected = witness()
    errors, paths, screens = [], [], {}
    allowed = {'/', '/portal.js', '/portal.css', '/guide.css', '/plot.js', '/archive/Fig5.json',
               '/research.js', '/research.css', '/ScienceCatalog.json', '/ScienceDecisions.json',
               '/iris.js', '/archive/Iris2022.json', '/iris.css'}
    with sync_playwright() as pw:
        browser = getattr(pw, engine).launch(headless=True)
        context = browser.new_context(locale='ru-RU', viewport={'width': 1280, 'height': 960},
                                      service_workers='block')

        def guard(route):
            request = route.request
            path = urlsplit(request.url).path
            if request.method != 'GET' or path not in allowed or request.url != url+path[1:]:
                errors.append(request.method+' '+request.url)
                route.abort()
                return
            paths.append(path)
            route.continue_()

        context.route('**/*', guard)
        page = context.new_page()
        page.set_default_timeout(6000)
        page.on('pageerror', lambda exc: errors.append(str(exc)))
        page.on('websocket', lambda socket: errors.append(socket.url))
        find = page.locator
        card = find('#irisPairs')
        field = find('#pairShift')
        feedback = find('#pairFeedback')

        def fit():
            check(page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Horizontal overflow')

        def shot(name):
            data = card.screenshot(path=output/(name+'.png'))
            screens[name] = sha256(data).hexdigest()

        page.goto(url+'#research/30.05')
        expect(find('#irisPairsOpen')).to_be_visible()
        check('/archive/Iris2022.json' not in paths, 'Opened a pilot without a request')
        local = page.evaluate('JSON.stringify(localStorage)')
        # Swapping two same-class answers preserves totals but invalidates the record.
        broken = json.loads(archive)
        row = broken['authorRecords'][4]
        bits = list(row['bits'])
        a, b = [bits.index(digit, 50, 100) for digit in '01']
        bits[a], bits[b] = bits[b], bits[a]
        row['bits'] = ''.join(bits)
        page.route('**/archive/Iris2022.json', lambda route: route.fulfill(json=broken), times=1)
        find('#irisPairsOpen').press('Enter')
        expect(card).to_contain_text('Не удалось проверить архив')
        expect(card.locator('table')).to_have_count(0)
        expect(find('#researchDecision')).to_be_visible()
        with page.expect_response(url+'archive/Iris2022.json') as valid:
            find('#irisPairsOpen').press('Enter')
        check(json.loads(valid.value.body()) == stages, 'Another archive')
        expect(find('#pairStage')).to_be_focused()
        expect(find('#pairStage')).to_have_value('05')
        expect(find('#pairObject')).to_have_value('61')
        timing, tick = find('#pairTiming'), find('#pairTicks')
        expect(find('#pairGrid')).to_be_hidden()
        for wrong in ('', '0,5', '0,25 мс', '0.25x'):
            field.fill(wrong)
            field.press('Enter')
            expect(feedback).to_have_attribute('data-state', 'retry')
            expect(field).to_be_focused()
        for value in ('0,25', '0.25'):
            field.fill(value)
            field.press('Enter')
            expect(feedback).to_have_attribute('data-state', 'ok')
        expect(find('#pairIndices')).to_contain_text('на такт 601, в Lag на такт 601')
        for wrong in ('0,25', '1', '0.0', '0 мс', ''):
            tick.fill(wrong)
            tick.press('Enter')
            expect(timing).to_have_attribute('data-state', 'retry')
            expect(tick).to_be_focused()
        tick.fill('0')
        tick.press('Enter')
        expect(timing).to_have_attribute('data-state', 'ok')
        expect(timing).to_contain_text('равен 0 мс')
        card.locator('summary').press('Enter')
        expect(card.locator('details table')).to_be_visible()
        fit()
        shot('stage05')
        find('#pairStage').press('ArrowDown')
        expect(find('#pairStage')).to_have_value('06')
        expect(field).to_have_value('')
        expect(feedback).to_be_empty()
        expect(find('#pairGrid')).to_be_hidden()
        expect(tick).to_have_value('')
        expect(timing).to_be_empty()
        field.fill('0.75')
        field.press('Enter')
        expect(feedback).to_have_attribute('data-state', 'ok')
        expect(find('#pairIndices')).to_contain_text('на такт 601, в Lag на такт 602')
        tick.fill('0')
        tick.press('Enter')
        expect(timing).to_have_attribute('data-state', 'retry')
        tick.fill('1')
        tick.press('Enter')
        expect(timing).to_have_attribute('data-state', 'ok')
        expect(timing).to_contain_text('равен 0,5 мс')
        field.fill('0,25')
        expect(find('#pairGrid')).to_be_hidden()
        expect(timing).to_be_empty()
        find('#pairObject').select_option('134')
        expect(field).to_have_value('')
        expect(feedback).to_be_empty()
        page.set_viewport_size({'width': 320, 'height': 940})
        field.fill('0,75')
        field.press('Enter')
        tick.fill('1')
        tick.press('Enter')
        expect(timing).to_have_attribute('data-state', 'ok')
        card.locator('summary').press('Enter')
        fit()
        shot('mobile')
        # Collect all rows from the rendered tables, independent of which selectors are initially active.
        measured = card.evaluate("""section=>{
          const pick=(id,value)=>{
            const box=section.querySelector('#'+id);
            box.value=value;box.dispatchEvent(new Event('change'));
          };
          const out=[];
          for (const stage of section.querySelectorAll('#pairStage option')){
            pick('pairStage',stage.value);
            for (const id of section.querySelectorAll('#pairObject option')){
              pick('pairObject',id.value);
              const table=section.querySelector('table');
              const cells=Array.from(table.tBodies[0].rows,row=>
                Array.from(row.cells,cell=>Number(cell.textContent.replace(',','.'))));
              out.push([stage.value,id.value,table.caption.textContent,cells,
                        table.nextElementSibling.textContent,document.documentElement.scrollWidth <= innerWidth]);
            }
          }
          return out;
        }""")
        check([(n, i) for n, i, *_ in measured] == [(f'{n:02d}', i) for n in range(1, 15) for i in expected],
              'Incomplete stage/object selection')
        for stage, obj, caption, cells, note, fits in measured:
            n, i = int(stage), int(obj)
            source = stages['authorRecords'][n-1]
            check(f'replay-stage-{stage} и replay-lag-{stage} · объект № {i}' == caption, caption)
            truth = [[k+1, source['D'][k], source['S'][k],
                      expected[obj][0][k]/1000, expected[obj][n][k]/1000] for k in range(5)]
            check(cells == truth and fits, caption)
            answer, target = int(source['bits'][i-1]), int(51 <= i <= 100)
            result = 'верное решение' if target == answer else 'ложный отклик' if answer else 'пропуск'
            check(f"ошибок — {stages['publishedErrors'][n-1]} из 150." in note and
                  f'№ {i} ожидается {target}, ответ в авторской записи — {answer} ({result})' in note, note)
        grid = []
        for n, obj, *_ in measured:
            find('#pairStage').select_option(n)
            find('#pairObject').select_option(obj)
            start = (int(obj)-1)*1334
            def earliest(delay):
                return next(k for k in range(598,605)
                            if (start+k)*500/1e6-start*500/1e6 >= 0.1+delay/1e6)
            a, b = (expected[obj][index][4] for index in (0,int(n)))
            before, after = earliest(a), earliest(b)
            field.fill(str((b-a)/1000))
            field.press('Enter')
            expect(find('#pairIndices')).to_contain_text(f'на такт {before}, в Lag на такт {after}')
            tick.fill(str(after-before))
            tick.press('Enter')
            expect(timing).to_have_attribute('data-state','ok')
            fit()
            grid.append([n,obj,before,after])
        controls = json.loads((PORTAL.parents[1]/'Docs/ResearchPortal/IrisPairs.json').read_bytes())['projects']
        checks = 0
        for n in ('05', '06'):
            find('#pairStage').select_option(n)
            ref = stages['authorRecords'][int(n)-1]['bits']
            for obj in expected:
                find('#pairObject').select_option(obj)
                card.locator('summary').press('Enter')
                visible = card.locator('details tbody tr').evaluate_all(
                    'rows=>rows.map(row=>Array.from(row.cells,cell=>cell.textContent))')
                for i, label in enumerate(('Архив', 'Stage'+n, 'Lag'+n)):
                    bits = ref if i == 0 else controls[label]['bits']
                    false = (bits[:50]+bits[100:]).count('1')
                    missed = bits[50:100].count('0')
                    changed = [j for j, (a, b) in enumerate(zip(ref, bits), 1) if a != b]
                    check(visible[i] == [label, bits[int(obj)-1], str(false), str(missed), str(false+missed),
                                         str(len(changed)) if i else '—'], str(visible))
                    if changed:
                        expect(card.locator('details')).to_contain_text('№ '+', '.join(map(str, changed))+'.')
                fit()
                checks += 1
        find('#pairStage').select_option('07')
        expect(card.locator('details')).to_have_count(0)
        expect(card).to_contain_text('для этапов 05 и 06')
        expect(find('#researchSolution')).to_be_hidden()
        expect(find('#researchReasoning')).to_be_empty()
        card.locator('[href="#iris2022"]').press('Enter')
        expect(find('#irisLesson')).to_be_visible()
        expect(find('#irisObjects button')).to_have_count(50)
        page.go_back()
        expect(find('#irisPairsOpen')).to_be_visible()
        check(page.evaluate('JSON.stringify(localStorage)') == local, 'Unexpected progress')
        check(not errors and set(paths) == allowed, str((errors, set(paths) ^ allowed)))
        browser.close()
    return dict(browser=engine, status='passed', screens=screens, requests=sorted(set(paths)), tables=len(measured),
                checkedInputs=sum(len(row[3]) for row in measured), comparisons=checks, corruptedArchiveRejected=True,
                retryPassed=True, progressChanged=False, modelStarted=False, fifthFronts=grid)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe', required=True, type=Path)
    parser.add_argument('--browser', choices=('chromium', 'firefox'), required=True)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=False)
    with serve(args.exe.resolve(strict=True)) as url:
        result = exercise(args.browser, url, args.out)
    result['executable'] = sha256(args.exe.read_bytes()).hexdigest()
    report = json.dumps(result, indent=2)
    (args.out/'report.json').write_text(report+'\n', encoding='utf-8')
    print(report)
