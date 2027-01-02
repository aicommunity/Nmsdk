"""Check the optional developer lab over a real local portal, with no dispatcher."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile

from playwright.sync_api import expect, sync_playwright
from browser_fig5 import serve, check


def exercise(args, origin, fulfill=None):
    errors, requests, geometry = [], set(), []

    local_only=False
    signals=[]

    def intercept(route):
        if local_only:
            errors.append('network request while reviewing a local file')
            route.abort()
            return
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

        def verify_signal(content, ok, text):
            choose=loc('#devChooseSignal')
            with page.expect_file_chooser() as picker:
                choose.press('Enter' if ok else 'Space')
            picker.value.set_files({'name':'Stimulus.Output.txt','mimeType':'text/plain','buffer':content})
            expect(loc('#devSignalNote')).to_contain_text(text)
            checked('#devSignalNote',ok)
            expect(choose).to_be_focused()
            expect(loc('#devSignalFile')).to_have_value('')

        def verify_pair(content, ok, text):
            choose=loc('#devChoosePair')
            with page.expect_file_chooser() as picker:
                choose.press('Enter' if ok else 'Space')
            picker.value.set_files({'name':'Stimulus.Output.txt','mimeType':'text/plain','buffer':content})
            expect(loc('#devPairNote')).to_contain_text(text)
            checked('#devPairNote',ok)
            expect(choose).to_be_focused()
            expect(loc('#devSecondFile')).to_have_value('')

        def series(level,extra=None):
            active={2,3,4,10,11,12,18,19,20,extra}
            return ''.join(f'{k:08d} {k/1000} \t{level if k in active else 0}\t\t\r\n'
                           for k in range(24)).encode()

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
            expect(loc('#devInstalled')).to_have_attribute('aria-pressed','true')
            steps=loc('#devInstalledSteps')
            expect(steps).to_contain_text('NeuroModelerLauncher.exe')
            expect(loc('.dev-steps')).to_be_hidden()
            expect(loc('#devKit21')).to_have_attribute('aria-pressed','true')
            expect(loc('#devKit21')).to_have_text('По описи комплекта')
            expect(steps).to_contain_text('Сверьте version')
            expect(steps).not_to_contain_text('14.52.37025')
            def check_reopen(copy):
                blocks=steps.locator('details').nth(2).locator('pre')
                expect(blocks).to_have_count(2)
                expect(blocks.first).to_contain_text(copy)
                expect(blocks.first).not_to_contain_text('developer-gui')
                expect(blocks.last).to_contain_text('developer-gui')
                expect(blocks.last).not_to_contain_text(copy)
            check_reopen('Copy-Item')
            expect(steps).to_contain_text('0.0.0.24')
            expect(steps).to_contain_text('CTest = $LASTEXITCODE')
            expect(steps).not_to_contain_text('Shape03')
            loc('#devKit20').click()
            expect(loc('#devKit20')).to_have_attribute('aria-pressed','true')
            expect(steps).to_contain_text('14.52.37025')
            loc('#devKit21').press('Enter')
            expect(loc('#devKit21')).to_have_attribute('aria-pressed','true')
            expect(steps).to_contain_text('14.44.35207')
            expect(steps).to_contain_text('Full/layout.json')
            expect(steps).not_to_contain_text('14.52.37025')
            expect(steps).to_contain_text('Confirm-CourseFile21')
            expect(steps).to_contain_text('CheckDeveloper.cmake')
            expect(steps).to_contain_text('SHA-256 из отдельной описи')
            loc('#devKitLinux').press('Enter')
            expect(loc('#devKit21')).to_have_attribute('aria-pressed','true')
            expect(steps).to_contain_text('confirm_course_file21')
            check_reopen('cp -R')
            expect(steps).to_contain_text('Shape02')
            expect(steps).to_contain_text('Shape03')
            expect(steps).to_contain_text('CTest = $result')
            expect(steps).to_contain_text('Full/Medium/layout.json')
            expect(steps).to_contain_text('DeveloperTools.tar.gz')
            expect(steps).not_to_contain_text('CheckDeveloper.cmake')
            loc('#devKit20').click()
            expect(steps).not_to_contain_text('confirm_course_file21')
            expect(steps).not_to_contain_text('Shape03')
            expect(steps).to_contain_text('1feca2901e7de2fe42d9a5c3e7f8c3d0006dd8723bbdb422a19cfcf38e44e507')
            expect(loc('#devInstalledSteps')).to_contain_text('developer-console')
            expect(loc('#devInstalledSteps')).to_contain_text('developer-gui')
            expect(loc('#devInstalledSteps')).to_contain_text('BuildDeveloper')
            expect(loc('#devInstalledSteps')).not_to_contain_text('.exe')
            loc('#devInstalledSteps summary').nth(1).click()
            shot('09-installed','#courseDev')
            loc('#devSources').click()
            expect(loc('.dev-steps')).to_contain_text('NeuroModelerConsole.exe')
            loc('#devLinux').click()
            expect(loc('.dev-steps')).to_contain_text('python3 -B')
            expect(loc('.dev-steps')).not_to_contain_text('.exe')
            shot('03-linux','#courseDev')
            loc('#devReport').click()
            local_only=True
            verify_signal(b' '*16385,False,'16 КиБ')
            verify_signal(b'HIDDEN_SENTINEL',False,'24 строки')
            expect(loc('body')).not_to_contain_text('HIDDEN_SENTINEL')
            verify_signal(series(0.75, extra=5),False,'такте 5')
            expect(loc('#devSignalStrip [aria-pressed=true]')).to_have_text('5')
            for control,half in getattr(args,'signals',None) or [(None,None)]:
                raw=control.read_bytes() if control else series(0.75)
                changed=half.read_bytes() if half else series(0.375)
                verify_signal(raw,True,'Совпали все 24')
                verify_pair(raw,False,'Обе записи совпали')
                verify_pair(series(0.375,extra=5),False,'Проверьте такты 5')
                expect(loc('#devSignalTick')).to_contain_text('Такт 5 ')
                verify_pair(series(0.25),False,'На такте 2 получено 0,25')
                if getattr(args,'shifted',None):
                    verify_pair(args.shifted.read_bytes(),False,'Проверьте такты 1, 4, 9, 12, 17, 20')
                    expect(loc('#devSignalTick')).to_contain_text('Такт 1 ')
                verify_pair(changed,True,'Изменились 9 из 24')
                expect(loc('#devSignalStrip svg path')).to_have_count(48)
                loc('#devSignalStrip .dev-cell').nth(4).press('Enter')
                expect(loc('#devSignalTick')).to_contain_text('Слева исходный ряд 0,75, справа второй 0,375')
                if not signals:
                    shot('11-comparison','#courseDev')
                verify_pair(b'bad data',False,'24 строки')
                expect(loc('#devSignalStrip svg path')).to_have_count(24)
                verify_pair(changed,True,'Первое отличие на такте 2')
                loc('#devHalf').press('Space')
                expect(loc('#devPair')).to_be_hidden()
                expect(loc('#devSignalStrip svg path')).to_have_count(24)
                checked('#devSignalNote',False)
                expect(loc('#devSignalNote')).to_contain_text('такте 2')
                verify_signal(changed,True,'0,375')
                expect(loc('#devSignalStrip .dev-cell')).to_have_count(24)
                loc('#devSignalStrip .dev-cell').nth(23).press('Enter')
                expect(loc('#devSignalTick')).to_contain_text('0,023 с')
                if control:
                    signals.append([sha256(v).hexdigest() for v in (raw,changed)])
                loc('#devControl').click()
                checked('#devSignalNote',False)
                loc('#devHalf').click()
                checked('#devSignalNote',True)
                if len(signals)<=1:
                    shot('10-measurement','#courseDev')
                loc('#devClearSignal').click()
                expect(loc('#devSignalNote')).to_have_text('Файл не выбран.')
                expect(loc('#devSignalStrip .dev-cell')).to_have_count(0)
                loc('#devControl').click()
            verify_file(b' '*16385, False, '16 КиБ')
            verify_file(b'{',False,'прочитать')
            verify_file(b'{"q":"HIDDEN_SENTINEL"}',False,'--standard')
            expect(loc('body')).not_to_contain_text('HIDDEN_SENTINEL')
            if args.summary:
                report=json.loads(args.summary.read_text('utf8'))
                for code in (0,1,2):
                    bad=deepcopy(report)
                    bad['invalid_width'].update(check_config=code,diagnostic=False)
                    verify_file(json.dumps(bad).encode(),False,f'Код {code} сам по себе')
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
            local_only=False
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
            loc('#devKit21').press('Enter')
            expect(loc('#devInstalledSteps')).to_contain_text('0.0.0.21')
            loc('#devInstalledSteps summary').nth(1).press('Enter')
            shot('07-mobile-build','#courseDev')
            loc('#devReport').click()
            local_only=True
            verify_signal(series(0.75),True,'Совпали все 24')
            verify_pair(series(0.375),True,'Изменились 9 из 24')
            loc('#devSignalStrip .dev-cell').nth(5).press('Enter')
            expect(loc('#devSignalTick')).to_contain_text('Слева исходный ряд 0, справа второй 0.')
            shot('08-mobile-report','#courseDev')
            loc('#devClearSignal').click()
            expect(loc('#devPair')).to_be_hidden()
            expect(loc('#devSignalStrip .dev-cell')).to_have_count(0)
            local_only=False
            page.goto(origin+'#course/99')
            expect(loc('#courseIndex > li')).to_have_count(9)
            check('dispatch.js' not in requests, 'control disabled')
            check(not errors, errors)
            return {'browser':args.browser,'version':browser.version,'transport':'fixture' if fulfill else 'portal',
                    'status':'passed','control':False,'topics':ids,'keyboardPicker':True,'requests':sorted(requests),'geometry':geometry,'summary':bool(args.summary),
                    'signals':signals,'localFilesOnly':True,
                    'shifted':sha256(args.shifted.read_bytes()).hexdigest() if getattr(args,'shifted',None) else None}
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
    parser.add_argument('--shifted',type=Path,help='Optional control shifted one tick earlier')
    parser.add_argument('--signals',type=Path,nargs=2,action='append',metavar=('CONTROL','HALF'),
                        help='Optional pairs of recorded Example01 signals, control then halved output')
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        args.out=args.out or Path(tmp)/'developer'
        args.out.mkdir(parents=True,exist_ok=False)
        with serve(args.exe.resolve(strict=True)) as url:
            report=exercise(args,url)
        data=json.dumps(report,indent=2,ensure_ascii=False)
        (args.out/'report.json').write_text(data+'\n',encoding='utf-8')
        print(data)
