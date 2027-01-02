"""Visit each topic with a clean history and then complete all exercises on a real Qt portal."""
import argparse
import json
from pathlib import Path
import tempfile

from playwright.sync_api import expect, sync_playwright
from browser_fig5 import serve
from browser_course_archive import archive_exercises

HERE = Path(__file__).resolve().parent


def sized(page):
    return page.evaluate("""() => {
      const row = [...document.querySelectorAll('#courseBody table, #courseBody input, #courseBody svg, #courseBody textarea')];
      const rect = el => el.getBoundingClientRect();
      return {viewport:innerWidth, width:document.documentElement.scrollWidth,
        clipped:row.filter(el => rect(el).width && (rect(el).left < -1 || rect(el).right > innerWidth+1))
              .map(el=>el.tagName+' '+el.id)};
    }""")


def exercise(args,origin):
    errs=[]
    requests=set()

    def intercept(route):
        link=route.request.url
        if link.startswith(origin) and route.request.method=='GET':
            requests.add(link.removeprefix(origin))
            route.continue_()
        else:
            errs.append(link)
            route.abort()

    measurements=[]
    with sync_playwright() as pw:
        browser=getattr(pw,args.browser).launch(headless=True)
        # Avoid any dependency on data stored by a previously visited lesson.
        fresh=[]
        returns=[]
        routes={'04':[('28.01','04/04a')], '05':[('30.01','05/05a'),('30.05','05')]}
        for i in range(9,0,-1):
            code=f'{i:02d}'
            isolated=browser.new_page(locale='ru-RU',viewport={'width':320,'height':750},service_workers='block')
            isolated.route('**/*',intercept)
            isolated.on('pageerror',lambda e:errs.append(str(e)))
            isolated.goto(origin+'#course/'+code)
            expect(isolated.locator('#task-'+code+'a')).to_be_visible()
            expect(isolated.locator('#task-'+code+'b')).to_be_visible()
            expect(isolated.locator('#coursePractice [data-status="verified"]')).to_have_count(0)
            expect(isolated.locator('#courseNotice')).to_be_hidden()
            if code=='09':
                expect(isolated.locator('#courseStarter')).to_be_visible()
            if isolated.evaluate("!!localStorage.getItem('NeuroModeler.course.v1')"):
                raise ValueError('Opening a topic created a personal result')
            studies=routes.get(code,[])
            expect(isolated.locator('#courseBody a[href^="#research/"]')).to_have_count(len(studies))
            for key, destination in studies:
                draft=isolated.locator('#answer-04a-cs' if code=='04' else '#answer-05a-changed')
                note=isolated.locator('#courseNote')
                draft.fill('2')
                note.fill('Гипотеза для '+key)
                before=isolated.evaluate("localStorage.getItem('NeuroModeler.course.v1')")
                isolated.locator(f'#courseBody a[href="#research/{key}"]').press('Enter')
                case=isolated.locator(f'.rsCase[data-study="{key}"]')
                expect(case).to_be_visible()
                expect(case.locator('#researchSolution')).to_be_hidden()
                case.locator('input[name=conclusion]').first.check()
                case.locator('#researchDecide').press('Enter')
                expect(case.locator('#researchReasoning')).not_to_be_empty()
                if isolated.evaluate('document.documentElement.scrollWidth>innerWidth'):
                    raise ValueError('clipped publication '+key)
                case.locator(f'a[href="#course/{destination}"]').press('Enter')
                if '/' in destination:
                    expect(isolated.locator('#task-'+destination.split('/')[1])).to_be_focused()
                expect(draft).to_have_value('2')
                expect(note).to_have_value('Гипотеза для '+key)
                expect(isolated.locator('#coursePractice [data-status="verified"]')).to_have_count(0)
                if not before or before!=isolated.evaluate("localStorage.getItem('NeuroModeler.course.v1')"):
                    raise ValueError('A paper decision changed course records')
                returns.append(key)
            fresh.append(code)
            isolated.close()
        page=browser.new_page(locale='ru-RU',viewport={'width':320,'height':750},service_workers='block')
        page.on('pageerror',lambda e:errs.append(str(e)))
        page.on('console',lambda msg:errs.append(msg.text) if msg.type=='error' else None)
        page.route('**/*',intercept)
        page.set_default_timeout(6500)
        q=page.locator
        def visit(code):
            page.goto(origin+'#course/'+code)
            expect(q(f'#task-{code}a')).to_be_visible()
            expect(q('#courseArchive')).to_be_hidden()
            if code in ('01','04','05','06'): expect(q('#courseBody svg')).to_be_visible()
            if code=='09': expect(q('#courseStarter')).to_be_visible()
        def verify(label):
            row=dict(label=label,**sized(page))
            measurements.append(row)
            if row['clipped'] or row['width']>row['viewport']: raise ValueError(row)
        def shot(name,element=None):
            (page if element is None else q(element)).screenshot(path=args.out/(name+'.png'))
        try:
            visit('09')
            q('#courseStarter > summary').click()
            expect(q('#courseStarter .cr-record')).to_have_count(4)
            verify('09 starter')
            shot('starter','#courseStarter')
            expect(q('#coursePractice [data-status="verified"]')).to_have_count(0)
            q('#courseTrail a').click()
            expect(q('#courseIndex [data-topic]')).to_have_count(9)
            expect(q('#courseArchive')).to_be_visible()
            expect(q('#courseSignals')).to_be_visible()
            verify('index')
            shot('index-small')
            q('#courseIndex [data-topic="01"]').focus()
            page.keyboard.press('Enter')
            expect(q('#task-01a')).to_be_visible()
            for code in ('01','02','03','04','05','06','07','08','09'):
                visit(code)
                q('#hint-'+code+'a > summary').click()
                if code=='05':
                    q('#courseBody figure details summary').click()
                    expect(q('#courseBody figure tbody tr')).to_have_count(14)
                    shot('iris-small','#courseBody figure')
                if code=='07':
                    expect(q('#courseBody code.cr-values')).to_have_text('0.015 0.060 0.090')
                    if q('#courseBody .cr-table tbody th').all_text_contents()!=['0.015','0.060','0.090']:
                        raise ValueError('incompatible series input')
                    shot('series-small','#courseBody .cr-main > article:first-of-type')
                verify(code)
                expect(q('#coursePractice [data-status="verified"]')).to_have_count(0)
            visit('04')
            q('#answer-04a-cs').fill('2,181')
            page.reload()
            expect(q('#answer-04a-cs')).to_have_value('2,181')
            q('#check-04a').click()
            expect(q('#review-04a')).to_be_hidden()
            q('#answer-04a-ia').fill('2,75')
            q('#check-04a').click()
            expect(q('#feedback-04a')).to_have_attribute('data-ok','false')
            q('#review-04a summary').click()
            expect(q('#review-04a')).to_contain_text('102,125')
            q('#answer-04a-ia').fill('2.522')
            page.keyboard.press('Enter')
            expect(q('#feedback-04a')).to_have_attribute('data-ok','true')
            page.reload()
            expect(q('#feedback-04a')).to_have_attribute('data-ok','true')
            q('#history-04a summary').click()
            expect(q('#history-04a li')).to_have_count(2)
            verify('04 retries')
            shot('task-small','#task-04a')
            q('#courseNote').fill('Условие эксперимента')
            q('#courseBody a[href="#help/neuron-lab/model"]').click()
            expect(q('#guideArticle')).to_be_visible()
            page.go_back()
            expect(q('#courseNote')).to_have_value('Условие эксперимента')
            page.set_viewport_size({'width':1240,'height':890})
            visit('06')
            shot('fig5')
            q('#courseTrail a').click()
            expect(q('#courseIndex')).to_be_visible()
            expect(q('#courseIndex [data-topic="04"]')).to_contain_text('1 / 2')
            shot('index')
            page.goto(origin+'#course/09/09b')
            expect(q('#task-09b')).to_be_focused()
            page.goto(origin+'#course/99')
            expect(q('#courseIndex')).to_be_visible()
            page.goto(origin+'#course/08')
            expect(q('#coursePractice [data-skill="browser"]')).to_have_attribute('data-status','pending')
            # Adapter contract only, synthetic proof. This browser test does not run a model.
            result=page.evaluate("""async () => {
                const {recordPractice}=await import('./course.js');
                const proof={topic:'08',skill:'browser',action:'submit',interface:'browser',
                  runKey:'1'.repeat(64),proofKey:'2'.repeat(64),completedAt:1760000000000};
                return [recordPractice(proof),recordPractice(proof)];
            }""")
            if result!=[True,False]: raise ValueError('duplicate evidence')
            page.reload()
            expect(q('#coursePractice [data-skill="browser"]')).to_have_attribute('data-status','verified')
            q('#courseTrail a').click()
            page.evaluate("window.clears=0;window.addEventListener('nm-course-clear',()=>window.clears++)")
            q('#courseReset').click()
            page.keyboard.press('Escape')
            expect(q('#courseIndex [data-topic="04"]')).to_contain_text('1 / 2')
            q('#courseReset').click()
            q('#courseForget').click()
            if page.evaluate('window.clears')!=1:
                raise ValueError('clear event must occur exactly once for a successful deletion')
            expect(q('#courseIndex [data-topic="04"]')).to_contain_text('0 / 2')
            q('#courseSignals').click()
            expect(q('#fig5-signals')).to_be_visible()
            q('#signalsCourse').click()
            expect(q('#courseArchive')).to_be_visible()
            page.goto(origin+'#research')
            expect(q('#researchList')).to_be_visible()
            page.goto(origin+'#components')
            expect(q('#componentCount')).to_be_visible()
            page.set_viewport_size({'width':320,'height':750})
            questions=json.loads((HERE/'CourseAnswers.json').read_bytes())
            for case in questions:
                task=case['task']
                if task.endswith('a'):
                    visit(task[:2])
                for field,value in case['accepted'].items():
                    q('#answer-'+task+'-'+field).fill(value)
                q('#check-'+task).click()
                expect(q('#feedback-'+task)).to_have_attribute('data-ok','true')
                q('#review-'+task+' summary').click()
                verify('review '+task)
                expect(q('#coursePractice [data-status="verified"]')).to_have_count(0)
            page.goto(origin+'#course')
            expect(q('#courseIndex')).to_be_visible()
            expect(q('#courseBody progress')).to_have_attribute('value','18')
            expect(q('#courseProofCount')).to_contain_text('0')
            page.evaluate("localStorage.setItem('NeuroModeler.course.v1','{')")
            page.reload()
            expect(q('#courseNotice')).to_be_visible()
            if page.evaluate("localStorage.getItem('NeuroModeler.course.v1')")!='{':
                raise ValueError('corrupt local state replaced')
            aux=browser.new_page(locale='ru-RU',viewport={'width':320,'height':750},service_workers='block')
            aux.route('**/*',intercept)
            aux.on('pageerror',lambda e:errs.append(str(e)))
            archive=archive_exercises(aux,origin,args.out/'archive')
            aux.close()
            if errs or any(link.startswith('api/') for link in requests):
                raise ValueError((errs,sorted(requests)))
            return {'browser':args.browser,'engine':browser.version,'viewports':measurements,
                'status':'passed','topics':9,'fresh':fresh,'studyRoutes':returns,'requests':sorted(requests),'archive':archive,'checkedForms':len(questions),'errors':errs,'practice':'synthetic adapter only'}
        except Exception:
            shot('failure')
            print(errs)
            print(page.locator('body').inner_text()[:420])
            raise
        finally:
            browser.close()



if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe',required=True,type=Path)
    parser.add_argument('--browser',choices=['chromium','firefox'],required=True)
    parser.add_argument('--out',type=Path)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        args.out=args.out or Path(tmp)/'course'
        args.out.mkdir(parents=True,exist_ok=False)
        with serve(args.exe.resolve(strict=True)) as url:
            report=exercise(args,url)
        data=json.dumps(report,indent=2,ensure_ascii=False)
        (args.out/'report.json').write_text(data+'\n',encoding='utf-8')
        print(data)
