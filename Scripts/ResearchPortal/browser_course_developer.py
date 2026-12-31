"""Check the optional developer lab over a real local portal, with no dispatcher."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import tempfile

from playwright.sync_api import expect, sync_playwright
from browser_fig5 import serve, check


def exercise(args, origin, fulfill=None):
    errors, requests, geometry = [], set(), []

    def intercept(route):
        url = route.request.url
        if not url.startswith(origin) or route.request.method != 'GET' or url.startswith(origin+'api/'):
            errors.append('unexpected request'); route.abort()
            return
        requests.add(url[len(origin):])
        if fulfill:
            fulfill(route)
        else:
            route.continue_()

    with sync_playwright() as pw:
        browser = getattr(pw, args.browser).launch(headless=True)
        page = browser.new_page(locale='ru-RU', viewport={'width':1360,'height':930}, service_workers='block')
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.on('response', lambda r: errors.append(r.status) if r.status != 200 else None)
        page.route('**/*', intercept)
        loc = page.locator
        page.set_default_timeout(5000)

        def shot(name, where=None):
            state = page.evaluate("""() => {
              const elements=[...document.querySelectorAll('#courseDev *')];
              return {width:innerWidth, scroll:document.documentElement.scrollWidth,
                clipped:elements.filter(n=>{
                  const r=n.getBoundingClientRect();
                  return r.width && (r.left < -1 || r.right>innerWidth+1);
                }).map(n=>n.id||n.tagName)}
            }""")
            geometry.append({'name':name, **state})
            page.screenshot(path=args.out/(name+'.png')) if not where else loc(where).screenshot(path=args.out/(name+'.png'))
            check(not state['clipped'] and state['width'] >= state['scroll'], state)

        def checked(target, ok):
            expect(loc(target)).to_have_attribute('data-ok', str(ok).lower())

        def verify_file(content, ok, text):
            choose=loc('#devChoose')
            with page.expect_file_chooser() as picker:
                choose.press('Enter' if ok else 'Space')
            picker.value.set_files({'name':'summary.json','mimeType':'application/json','buffer':content})
            expect(loc('#devValidation')).to_contain_text(text)
            checked('#devValidation', ok)
            expect(choose).to_be_focused()
            expect(loc('#devFile')).to_have_value('')

        try:
            page.goto(origin+'#course/10')
            expect(loc('html')).to_have_attribute('data-dispatch','off')
            expect(loc('#devPredict')).to_have_attribute('aria-pressed','true')
            expect(loc('#courseIndex')).to_have_count(0)
            expect(loc('#coursePractice')).to_have_count(0)
            check('course.json' not in requests, 'Direct visit should not require the workbook')
            shot('01-forecast')
            loc('#devEnd').fill('4')
            loc('#devLevel').fill('0x1')
            loc('#devCount').fill('3')
            loc('#devWidth').fill('3')
            loc('#devCheck').press('Enter')
            expect(loc('#devPredictionNote')).to_contain_text('0 из 4')
            expect(loc('#devLevelHint')).to_contain_text('число')
            for name, value in zip(['End','Level','Count','Width'], ['5','0,75','9','1.5']):
                loc('#dev'+name).fill(value)
            loc('#devWidth').press('Enter')
            checked('#devPredictionNote', True)
            loc('#devCount').fill('8')
            expect(loc('#devPredictionNote')).to_contain_text('изменён')
            loc('#devClear').click()
            expect(loc('#devEnd')).to_be_focused()

            loc('#devLab').press('Space')
            cells=loc('#courseDev .dev-cell')
            expect(cells).to_have_count(24)
            expect(cells.first).to_be_disabled()
            for k in range(6):
                loc('#devStep').click()
                expect(loc('#devReading')).to_contain_text('Output = '+('0,75' if k in (2,3,4) else '0')+'.')
            loc('#devFinish').click()
            expect(loc('#devStep')).to_be_disabled()
            check([i for i in range(24) if cells.nth(i).get_attribute('aria-label').endswith('0,75')]
                  == [2,3,4,10,11,12,18,19,20], 'reference ticks')
            cells.nth(2).press('Enter')
            expect(loc('#devReading')).to_contain_text('0,002 с')
            page.evaluate('scrollTo(0,0)')
            shot('02-steps')
            loc('#devReset').click()
            expect(loc('#devReading')).to_contain_text('Output = 0.')
            loc('#devDefaults').click()
            loc('#devStep').click()
            expect(loc('#devReading')).to_contain_text('Output = 1.')
            loc('#devExample').click()
            loc('#devPeriodTicks').fill('2')
            expect(loc('#devStep')).to_be_disabled()
            loc('#devReset').click()
            checked('#devReading', False)
            expect(loc('#devFinish')).to_be_disabled()
            loc('#devMismatch').fill('4')
            loc('#devCompare').click()
            expect(loc('#courseDev')).to_contain_text('Такт 4 входит')
            loc('#devMismatch').fill('5')
            loc('#devCompare').click()
            expect(loc('#courseDev')).to_contain_text('Ошибка в условии продлевает')
            loc('#devAllow').click()
            checked('#devBoundary', False)
            loc('#devReject').click()
            checked('#devBoundary', True)
            loc('#devPeriodTicks').fill('3')
            loc('#devAmplitude').fill('0')
            loc('#devReset').click()
            loc('#devFinish').click()
            expect(loc('#devReading')).to_contain_text('интервал активен. Output = 0.')
            loc('#devBuild').click()
            expect(loc('.dev-steps')).to_contain_text('NeuroModelerConsole.exe')
            loc('#devLinux').click()
            expect(loc('.dev-steps')).to_contain_text('python3 -B')
            expect(loc('.dev-steps')).not_to_contain_text('.exe')
            shot('03-linux','#courseDev')
            loc('#devReport').click()
            verify_file(b' '*16385, False, '16 КиБ')
            verify_file(b'{',False,'прочитать')
            verify_file(b'{"q":"HIDDEN_SENTINEL"}',False,'--standard')
            expect(loc('body')).not_to_contain_text('HIDDEN_SENTINEL')
            if args.summary:
                report=json.loads(args.summary.read_text('utf8'))
                for phase in ('save','console','designer'):
                    bad=deepcopy(report)
                    bad['samples'][phase][10]=0.5
                    verify_file(json.dumps(bad).encode(),False,'такт 10')
                    loc('#devForget').click()
                verify_file(args.summary.read_bytes(),True,'Факт исполнения отдельно не проверен')
                shot('04-summary','#courseDev')
            loc('#devForget').click()
            expect(loc('#devValidation')).to_have_text('Файл не выбран.')
            check(page.evaluate("localStorage.getItem('NeuroModeler.course.v1')===null"),'workbook created')
            loc('#courseDev .dev-back').press('Enter')
            expect(page).to_have_url(origin+'#course')
            expect(loc('#courseIndex > li')).to_have_count(9)
            ids=loc('#courseIndex [data-topic]').evaluate_all('(links)=>links.map(a=>a.dataset.topic)')
            check(ids==[f'{i:02d}' for i in range(1,10)],ids)
            loc('#courseDeveloper').press('Enter')
            expect(page).to_have_url(origin+'#course/10')
            expect(loc('#devPredict')).to_be_visible()
            page.evaluate("""()=>window.dispatchEvent(new StorageEvent('storage',
                          {key:'NeuroModeler.course.v1',newValue:'{}'}))""")
            expect(loc('#devLab')).to_be_visible()
            page.set_viewport_size({'width':320,'height':850})
            shot('05-mobile-forecast','#courseDev')
            loc('#devLab').click()
            loc('#devFinish').click()
            shot('06-mobile-steps','#courseDev')
            loc('#devBuild').click()
            shot('07-mobile-build','#courseDev')
            loc('#devReport').click()
            shot('08-mobile-report','#courseDev')
            page.goto(origin+'#course/99')
            expect(loc('#courseIndex > li')).to_have_count(9)
            check('dispatch.js' not in requests, 'control disabled')
            check(not errors, errors)
            return {'browser':args.browser,'version':browser.version,'transport':'fixture' if fulfill else 'portal',
                    'status':'passed','control':False,'topics':ids,'keyboardPicker':True,'requests':sorted(requests),'geometry':geometry,'summary':bool(args.summary)}
        except Exception:
            page.screenshot(path=args.out/'failure.png')
            print(errors)
            raise
        finally:
            browser.close()


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe',required=True,type=Path)
    parser.add_argument('--browser',choices=['chromium','firefox'],required=True)
    parser.add_argument('--out',type=Path)
    parser.add_argument('--summary',type=Path,help='Optional full summary.json from roundtrip.py with --standard')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        args.out=args.out or Path(tmp)/'developer'
        args.out.mkdir(parents=True,exist_ok=False)
        with serve(args.exe.resolve(strict=True)) as url:
            report=exercise(args,url)
        data=json.dumps(report,indent=2,ensure_ascii=False)
        (args.out/'report.json').write_text(data+'\n',encoding='utf-8')
        print(data)
