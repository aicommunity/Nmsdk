// Use a new persistent test profile. The application alone writes the learner record.
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const [driver, root, step] = process.argv.slice(2);
assert.ok(path.isAbsolute(driver) && path.isAbsolute(root));
assert.match(step, /^0[1-7]$/);
const first = step === '01', absent = step === '05';
const {chromium} = require(driver);
const profile = path.join(root, 'profile');
const logs = path.join(root, 'logs');
const origin = 'http://127.0.0.1:18724';
const key = 'NeuroModeler.course.v1';
const stamp = text => crypto.createHash('sha256').update(text).digest('hex');
const store = (file, value) => fs.writeFileSync(path.join(logs, file), JSON.stringify(value)+'\n', {flag:'wx'});
const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

async function run() {
  assert.equal(fs.existsSync(profile), !first);
  const gold = first ? null : JSON.parse(fs.readFileSync(path.join(logs, '01-browser.json'), 'utf8'));
  const ctx = await chromium.launchPersistentContext(profile, {
    headless:true, serviceWorkers:'block', acceptDownloads:false,
    locale:'ru-RU', viewport:{width:1360,height:910}, timeout:60000,
    args:['--disable-background-networking','--disable-sync','--no-default-browser-check','--no-first-run',
      '--disable-component-update','--disable-extensions','--disable-background-timer-throttling',
      '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1','--no-proxy-server']
  });
  const errors = [];
  const report = {origin, step, browser:ctx.browser()?.version(), course:!absent, errors};
  let page;
  try {
    await ctx.route('**/*', route => {
      const r = route.request(), url = new URL(r.url());
      if (url.origin === origin && r.method() === 'GET') return route.continue();
      errors.push('blocked '+r.method()+' '+url.pathname);
      return route.abort();
    });
    page = ctx.pages()[0] || await ctx.newPage();
    page.on('pageerror', err => errors.push(String(err)));
    page.setDefaultTimeout(20000);
    const q = s => page.locator(s);
    async function check(name) {
      if (!absent) {
        await q('#feedback-04a[data-ok="true"]').waitFor();
        assert.equal(await q('#answer-04a-cs').inputValue(), '2,181');
        assert.equal(await q('#answer-04a-ia').inputValue(), '2.522');
        assert.equal(await q('#courseNote').inputValue(), '');
        if (!await q('#history-04a').evaluate(e => e.open)) await q('#history-04a summary').click();
        assert.equal(await q('#history-04a li').count(), 2);
        await q('#history-04a').scrollIntoViewIfNeeded();
      } else {
        const status = await page.evaluate(async () => (await fetch('/course.js')).status);
        assert.equal(status,404);
        assert.equal(await q('#answer-04a-cs').count(),0);
        report.disabledStatus = status;
      }
      const raw = await page.evaluate(k => localStorage.getItem(k), key);
      const record = JSON.parse(raw);
      const attempts = record.attempts['04a'];
      assert.equal(record.version,1);
      // The course stores the most recent attempt first.
      assert.deepEqual(attempts.map(t => t.ok), [true,false]);
      assert.ok(attempts[0].at >= attempts[1].at);
      assert.equal(attempts[0].inputs.ia,'2.522');
      assert.equal(attempts[1].inputs.ia,'2,75');
      const value = stamp(raw);
      if (gold) assert.equal(value,gold.value);
      if (report.value) assert.equal(value,report.value);
      report.value = value;
      report.count = attempts.length;
      await page.screenshot({path:path.join(logs,name+'.png'),animations:'disabled'});
    }
    const response = await page.goto(origin+(absent ? '/' : '/#course/04'));
    assert.equal(response.status(),200);
    assert.equal(new URL(page.url()).origin,origin);
    if (first) {
      await q('#answer-04a-cs').waitFor();
      assert.equal(await page.evaluate(k => localStorage.getItem(k),key),null);
      await q('#answer-04a-cs').fill('2,181');
      await q('#answer-04a-ia').fill('2,75');
      await q('#check-04a').click();
      await q('#feedback-04a[data-ok="false"]').waitFor();
      await q('#answer-04a-ia').fill('2.522');
      await q('#check-04a').click();
      await page.reload();
    }
    await check(step);
    if (first) {
      await q('#courseNote').fill('Амплитуда в копии 0,5');
      store('opened.json',report);
      const end = Date.now()+120000;
      while (!fs.existsSync(path.join(logs,'busy.ok'))) {
        if (Date.now() > end) throw Error('Timed out waiting for rejection');
        await sleep(100);
      }
      assert.equal(await q('#courseNote').inputValue(), 'Амплитуда в копии 0,5');
      report.unsavedWhileBusy = true;
      await page.reload();
      await check('01-after-refusal');
      report.reload = true;
    }
    assert.deepEqual(errors,[]);
  } catch (e) {
    if (page) await page.screenshot({path:path.join(logs,step+'-failed.png'),timeout:4000}).catch(()=>{});
    throw e;
  } finally { await ctx.close(); }
  store(step+'-browser.json',report);
}
run().catch(e=>{ console.error(e); process.exitCode=1; });
