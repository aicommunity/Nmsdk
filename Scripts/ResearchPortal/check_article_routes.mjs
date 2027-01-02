// Read-only test against a loopback portal. Add --control if installed, --workspace
// for the local practicum. No saved browser profile or submitted calculation.
// node check_article_routes.mjs --playwright /absolute/playwright/package \
//   --url http://127.0.0.1:PORT/ [--control] [--workspace] [--browser firefox] [--width 320]
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {parseArgs} from 'node:util';

export async function check({url, playwright, control=false, workspace=false,
                             browser='chromium', width='1360'}, fixture) {
  assert.match(url, /^http:\/\/127\.0\.0\.1:[1-9][0-9]{0,4}\/?$/);
  assert.ok(path.isAbsolute(playwright) && ['chromium','firefox'].includes(browser));
  assert.ok(['320','1360'].includes(String(width)));
  const base = new URL(url).href;
  const allowed = new Set(['/', '/portal.js', '/portal.css', '/guide.css', '/plot.js',
    '/archive/Fig5.json', '/archive/Iris2022.json', '/iris.js', '/iris.css',
    '/research.js', '/research.css', '/ScienceCatalog.json', '/ScienceDecisions.json']);
  if (workspace) {
    control = true;
    for (const p of ['/course.js','/course-proof.js','/course-model.js','/dispatch.js','/api/instances','/api/runs','/api/iris2022']) allowed.add(p);
  }
  const engine = createRequire(import.meta.url)(playwright)[browser];
  const app = await engine.launch({headless:true});
  const errors = [], gets = {};
  let series;
  try {
    const context = await app.newContext({locale:'ru-RU', serviceWorkers:'block',
      viewport:{width:Number(width),height:900}});
    await context.routeWebSocket('**/*', socket => {
      errors.push('Unexpected WebSocket');
      return socket.close();
    });
    await context.route('**/*', async route => {
      const req=route.request(), name=new URL(req.url()).pathname;
      if (req.method()!=='GET' || req.url()!==base+name.slice(1) || !allowed.has(name)) {
        errors.push(req.method()+' '+name);
        return route.abort();
      }
      gets[name]=(gets[name]||0)+1;
      try {
        if (fixture) {
          const result=fixture(name);
          if (name==='/api/iris2022') series=JSON.parse(result.body);
          return await route.fulfill(result);
        }
        const response=await route.fetch({maxRedirects:0, timeout:10000});
        assert.equal(response.status(),200,name);
        if (name==='/api/iris2022') series=await response.json();
        await route.fulfill({response});
      } catch(e) {
        errors.push(name+' '+e.message);
        await route.abort().catch(()=>{});
      }
    });
    const page=await context.newPage();
    page.setDefaultTimeout(10000);
    page.on('pageerror', e=>errors.push(e.message));
    const find=s=>page.locator(s);
    const visible=s=>find(s).waitFor({state:'visible'});
    async function enter(s) {
      await visible(s);
      await find(s).press('Enter');
    }
    async function layout() {
      assert.deepEqual(errors,[]);
      assert.equal(await find('#warning').isVisible(),false);
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),page.url());
    }
    async function article(id,target) {
      await enter('#papers a[href="#research"]');
      await enter('[data-study="'+id+'"]');
      await visible('.rsPractice a');
      assert.equal(await find('.rsPractice a').getAttribute('href'),'#'+target);
      await enter('.rsPractice a');
      await visible('#'+target);
    }
    const reader=control?'Открыть портал с локальным практикумом':'Управление расчётами';
    await page.goto(base+'#research');
    await article('28.01','fig5');
    assert.equal(await find('#control').count(),Number(control));
    assert.equal(await find('html').getAttribute('data-dispatch'),workspace?'on':'off');
    await visible('#cursor:enabled');
    for (const id of ['fig5','fig5-signals']) {
      if (id==='fig5-signals') await enter('#openSignals');
      const area='#'+id+' [data-fig-runs]';
      await visible(area);
      await layout();
      if (workspace) {
        await enter(area+' a[href="#control"]');
        await visible('#connection[data-state=online]');
        await visible('#queueTitle');
        await visible('#submitRun');
        await page.goBack();
        await visible(area);
      } else {
        assert.equal(await find(area+' a, '+area+' button').count(),0);
        assert.ok((await find(area).textContent()).includes(reader));
      }
    }
    await article('30.01','iris2022');
    await visible('#irisLesson');
    await visible('#irisDesktop > summary');
    assert.equal(gets['/api/iris2022'],undefined,'The archive must not poll for a new series');
    if (workspace) {
      const summary='#irisReproduce > summary';
      assert.match(await find(summary).innerText(),/Последняя серия/);
      await enter(summary);
      await visible('#irisNoControl:visible, #irisLive:visible #irisRefresh:enabled');
      assert.ok(gets['/api/iris2022']);
      assert.equal(await find('#irisRunIssue').isVisible(),false);
      assert.equal(series.ok,true);
      assert.equal(await find('#irisNoControl').isVisible(),!series.enabled);
      const active=['starting','running','cancelling'].includes(series.run?.state);
      const completed=series.run?.state==='completed';
      const canStart=series.enabled && !active;
      assert.equal(await find('#irisRunComparison').isVisible(),completed);
      assert.equal(await find('#irisStart').isVisible(),canStart);
      if (canStart) {
        await enter('#irisStart');
        await visible('#irisPlan:focus');
        await visible('#irisCost');
        await enter('#irisDismiss');
        await visible('#irisStart:focus');
        assert.equal(await find('#irisConfirm').isVisible(),false);
      }
      if (completed) {
        assert.equal(await find('#irisRunId').textContent(),series.run.id);
        assert.equal(await find('#irisReceiptHash').textContent(),series.run.receiptSha256);
        assert.equal(await find('#irisRows details').count(),14);
        await visible('#irisVerdict');
      }
    } else {
      await visible('#irisAccess');
      assert.ok((await find('#irisAccess').textContent()).includes(reader));
      assert.equal(await find('#irisReproduce').isVisible(),false);
      await enter('#irisDesktop > summary');
      assert.equal(await find('#irisStart').isVisible(),false);
    }
    await layout();
    return {ok:true, source:fixture?'fixture':'portal', browser, width:Number(width),
      control, workspace, gets, posts:0, comparison:await find('#irisRunComparison').isVisible()};
  } catch(e) {
    if (errors.length) throw Error(errors.join(', '),{cause:e});
    throw e;
  } finally { await app.close(); }
}

if (process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href) {
  const {values}=parseArgs({options:{url:{type:'string'}, playwright:{type:'string'},
    control:{type:'boolean'}, workspace:{type:'boolean'}, browser:{type:'string'}, width:{type:'string'}}});
  console.log(JSON.stringify(await check(values)));
}
