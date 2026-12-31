"""Exercise the three archive assignments in a fresh disposable browser context."""
import json

from playwright.sync_api import expect


def archive_exercises(page, url, output):
    q = page.locator
    count = 0
    negative = []
    output.mkdir(parents=True, exist_ok=True)

    def verify(expected):
        nonlocal count
        count = expected
        entries = page.evaluate("JSON.parse(localStorage.getItem('NeuroModeler.course.v1'))?.evidence||[]")
        assert len(entries) == expected, entries
        for row in entries:
            assert row['skill'] == row['interface'] == 'browser' and row['action'].startswith('archive-')
            assert sorted(row) == sorted('topic skill interface action completedAt proofKey runKey'.split())
        return entries

    def unchanged(label):
        page.wait_for_timeout(100)
        verify(count)
        negative.append(label)

    def type_value(node, text):
        node.fill('')
        node.press_sequentially(str(text))

    def go(topic):
        page.goto(url+'#course/'+topic)
        expect(q('#courseReadArchive')).to_be_visible()
        q('#courseReadArchive').click()
        expect(q('#archiveTask')).to_be_visible()
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        q('#archiveTask').screenshot(path=output/('topic-'+topic+'.png'))

    def done(topic, total):
        expect(q('#archiveTask')).to_have_attribute('data-complete','true')
        assert verify(total)[0]['topic'] == topic
        q('#archiveTask a').click()
        node=q('#coursePractice [data-skill=browser]')
        expect(node).to_have_attribute('data-status','verified')
        expect(node).to_contain_text('Подтверждена работа с архивом')
        expect(q('#coursePractice [data-status=verified]')).to_have_count(1)
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')

    def find(k):
        type_value(q('#signalTick'), k)
        q('#signalTick').press('Enter')
        expect(q('#signalSlider')).to_have_value(str(k))

    def peak_answers():
        q('#signalTask').select_option('peak')
        for field,value in zip(q('#peakStudy input').all(),['114,25','115,625','314,25','315,625']):
            type_value(field,value)
        q('#signalCheck').click()
        expect(q('#signalFeedback')).to_have_attribute('data-ok','true')

    def changed_answers():
        q('#irisTask').select_option('changes')
        for field,value in zip(q('#irisChangesTask input').all(),[12,6,1,0]):
            type_value(field,value)
        q('#irisCheck').click()

    def source():
        q('#signalAbout').click()
        q('#dismiss').click()
        q('#archiveTask [value=reference]').check()
        type_value(q('#archiveHz'),8000)

    page.goto(url+'#fig5-signals')
    expect(q('#signalLab')).to_be_visible()
    verify(0)
    for k in (913,924,2513,2524): find(k)
    peak_answers()
    page.goto(url+'#iris2022')
    q('#irisCompare45').click()
    changed_answers()
    page.reload()
    expect(q('#irisLesson')).to_be_visible()
    unchanged('public exercises and restored answers are separate')

    go('01')
    unchanged('open only')
    page.evaluate("""() => {
      const field=document.querySelector('#archiveHz');
      document.querySelector('#signalAbout').click();
      document.querySelector('#dismiss').click();
      field.value='8000';
      field.dispatchEvent(new Event('input',{bubbles:true}));
      document.querySelector('#archiveTask [value=reference]').click();
      document.querySelector('#signalNext').click();
    }""")
    q('#archiveSubmit').click()
    unchanged('simulated identification')
    source()
    find(800)
    q('#archiveSubmit').click()
    unchanged('front without preceding sample')
    find(799)
    q('#signalNext').click()
    type_value(q('#archiveHz'),5)
    q('#archiveSubmit').click()
    unchanged('stimulus frequency instead of sampling rate')
    type_value(q('#archiveHz'),8000)
    q('#archiveTask [value=current]').check()
    q('#archiveSubmit').click()
    unchanged('archive mistaken for own run')
    q('#archiveTask [value=reference]').check()
    q('#archiveSubmit').click()
    done('01',1)

    go('05')
    q('#irisCompare45').click()
    q('#irisTask').select_option('changes')
    q('#irisObjects button[value="57"]').click()
    q('#irisCheck').click()
    unchanged('default object is not a selection')
    q('#irisObjects button[value="54"]').click()
    q('#irisCheck').click()
    unchanged('old Iris answers')
    q('#irisCompareOrder').click()
    changed_answers()
    unchanged('different control protocol')
    q('#irisCompare45').click()
    page.evaluate("""() => {
      for(const id of [54,57]) document.querySelector('#irisObjects button[value="'+id+'"]').click();
    }""")
    q('#irisCheck').click()
    unchanged('simulated objects')
    q('#irisObjects button[value="54"]').click()
    q('#irisObjects button[value="57"]').focus()
    q('#irisObjects button[value="57"]').press('Enter')
    q('#irisCheck').click()
    unchanged('answer fields entered for a previous pair')
    changed_answers()
    done('05',2)

    go('06')
    for k in (913,924,2513,2524): find(k)
    q('#signalTask').select_option('peak')
    q('#signalCheck').click()
    unchanged('pre-filled peak times')
    page.reload()
    expect(q('#signalLab')).to_be_visible()
    expect(q('#archiveTask')).to_have_count(0)
    peak_answers()
    unchanged('old selections after reload')
    go('06')
    for k in (913,924,2513,2523): find(k)
    peak_answers()
    unchanged('one tick early')
    page.evaluate("""() => {
      document.querySelector('#signalTick').value='2524';
      document.querySelector('#signalSeek').requestSubmit();
    }""")
    q('#signalCheck').click()
    unchanged('synthetic seek')
    find(2524)
    q('#signalCheck').click()
    done('06',3)
    page.reload()
    expect(q('#coursePractice [data-skill=browser]')).to_have_attribute('data-status','verified')
    unchanged('repeat view after reload')
    page.goto(url+'#course')
    q('#courseReset').click()
    q('#courseForget').click()
    verify(0)
    go('06')
    q('#signalTask').select_option('peak')
    q('#signalCheck').click()
    unchanged('no reuse after deleting course history')
    for k in (913,924,2513,2524): find(k)
    peak_answers()
    done('06',1)
    # Keep header and extrema intact. Corrupt only one unrelated sample.
    def changed(route):
        original = route.fetch()
        data = original.json()
        data['samples'][17][2] += .00001
        route.fulfill(response=original, json=data)
    page.route("**/archive/Fig5.json", changed, times=1)
    page.reload()
    page.goto(url+'#course/01')
    q=page.locator
    q('#courseReadArchive').click()
    q('#signalAbout').click()
    q('#dismiss').click()
    q('#archiveTask [value=reference]').check()
    q('#archiveHz').press_sequentially('8000')
    q('#signalBack').click()
    q('#signalNext').click()
    q('#signalNext').click()
    q('#archiveSubmit').click()
    expect(q('#archiveTask')).to_contain_text('Не удалось подтвердить архив')
    assert page.evaluate("JSON.parse(localStorage['NeuroModeler.course.v1']).evidence.length")==1
    negative.append('replaced raw sample under unchanged metadata')
    return dict(topics=['01','05','06'],rejected=negative,afterReset=['06'])
