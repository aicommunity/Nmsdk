// Read-only browser check of one running portal. No external servers, calculations or saved profiles.
// node check_web_parts.mjs --playwright /absolute/playwright/package --url http://127.0.0.1:PORT/ \
//   --parts course,publications,control [--workspace] [--browser chromium|firefox]
import assert from 'node:assert/strict';
import {createRequire} from 'node:module';
import path from 'node:path';
import {pathToFileURL} from 'node:url';
import {parseArgs} from 'node:util';

const sections = {
  course: ['course'],
  publications: ['fig5', 'fig5-signals', 'research', 'iris2022'],
  control: ['control', 'servers']
};

function inventory(parts, online) {
  const files = ['/', '/portal.js', '/portal.css', '/plot.js', '/archive/Fig5.json',
    '/guide.js', '/guide.css', '/guide.json', '/components.js', '/components.css',
    '/components/ComponentGuide.json', '/components/properties.json'];
  if (parts.has('course')) files.push('/course.js', '/course-model.js', '/course-proof.js',
    '/course-developer.js', '/course.json', '/course-starter.json', '/course.css');
  if (parts.has('publications')) files.push('/research.js', '/research.css',
    '/ScienceCatalog.json', '/ScienceDecisions.json', '/iris.js', '/iris.css');
  if (parts.has('course') || parts.has('publications')) files.push('/archive/Iris2022.json');
  if (parts.has('control')) files.push('/network.js', '/network.css');
  if (online) files.push('/dispatch.js', '/api/servers', '/api/instances', '/api/runs');
  return new Set(files);
}

export async function check(url, parts, workspace, {playwright, browser = 'chromium'}) {
  assert.match(url, /^http:\/\/127\.0\.0\.1:[1-9][0-9]{0,4}\/?$/, 'Expected an IPv4 loopback portal URL');
  const base = new URL(url).href;
  assert.ok(parts.size && [...parts].every(key => Object.hasOwn(sections, key)), 'Invalid web sections');
  assert.ok(['chromium', 'firefox'].includes(browser) && path.isAbsolute(playwright));
  const engine = createRequire(import.meta.url)(playwright)[browser];
  assert.ok(!workspace || parts.has('control'), 'The portal must reject --workspace without control');
  const online = workspace;
  const landing = parts.has('publications') ? 'fig5' : parts.has('course') ? 'course' : 'control';
  const pages = ['help', 'components', ...[...parts].flatMap(key => sections[key])];
  const missing = Object.values(sections).flat().filter(key => !pages.includes(key));
  const allowed = inventory(parts, online);
  const counts = new Map(), errors = [], visits = [];
  const app = await engine.launch({headless: true});
  let step = 'startup';
  try {
    const context = await app.newContext({
      locale: 'ru-RU', viewport: {width: 1360, height: 900}, serviceWorkers: 'block'
    });
    // Do not follow a redirect, even from a reviewed GET route. Repeated polls
    // are legitimate while #control is open. No POST is part of this test.
    await context.routeWebSocket('**/*', socket => {
      errors.push('Unexpected WebSocket');
      return socket.close();
    });
    await context.route('**/*', async route => {
      const request = route.request(), {pathname} = new URL(request.url());
      if (request.method() !== 'GET' || request.url() !== base + pathname.slice(1) ||
          !allowed.has(pathname)) {
        errors.push('Unexpected ' + request.method() + ' ' + request.url());
        return route.abort();
      }
      counts.set(pathname, (counts.get(pathname) || 0) + 1);
      try {
        const response = await route.fetch({maxRedirects: 0, timeout: 10000});
        if (response.status() !== 200) {
          errors.push(pathname + ' HTTP ' + response.status());
          return await route.abort();
        }
        await route.fulfill({response});
      } catch (e) {
        errors.push(pathname + ' ' + e.message);
        await route.abort().catch(() => {});
      }
    });
    const tab = await context.newPage();
    tab.setDefaultTimeout(9000);
    tab.on('pageerror', e => errors.push(e.message));
    tab.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
    tab.on('popup', () => errors.push('Unexpected popup'));
    const find = selector => tab.locator(selector);
    const visible = selector => find(selector).first().waitFor({state: 'visible'});
    async function count(selector, number) {
      await visible(selector);
      assert.equal(await find(selector).count(), number, selector);
    }
    const routePage = hash => hash.split(/[/?]/)[0];
    const mainLink = page => 'header nav a[href="#' + page + '"]';
    async function inspect(hash) {
      const page = routePage(hash);
      await visible('#' + page + '.page');
      assert.deepEqual(await find('.page:visible').evaluateAll(nodes => nodes.map(n => n.id)), [page]);
      const current = sections.publications.includes(page) ? 'fig5' :
        page === 'servers' ? 'control' : page === 'components' ? 'help' : page;
      await visible(mainLink(current) + '[aria-current="page"]');
      if (hash === 'help') {
        await visible('#guideContents a[href="#help/console"]');
        assert.equal(await find('#guideContents a[href="#help/fig5-archive"]').count(),
          Number(parts.has('publications')));
      } else if (hash === 'help/fig5-archive') {
        if (parts.has('publications')) {
          await visible('#guideFig5 a[href="#fig5"]');
        } else {
          await visible('#guideContents');
          assert.match(await find('#guideStatus').innerText(), /Раздел не найден/);
        }
      } else if (hash === 'components') {
        await visible('#componentQuery');
        await visible('#components .cpCard a[data-component]');
      } else if (page === 'components') {
        await visible('#componentSelected');
        assert.equal(await find('#componentsTitle').innerText(), 'NPGenerator · Delay');
      } else if (hash === 'fig5') {
        await count('#plot .signal', 2);
        assert.ok(await find('#cursor').isEnabled());
      } else if (hash === 'fig5-signals') {
        await visible('#signalLab #signalSlider');
      } else if (hash === 'research') {
        await count('.rsWork', 12);
        await count('.rsQuestion', 49);
      } else if (hash === 'research/topic-110') {
        await count('#cable110 .rsTable', 4);
      } else if (hash === 'iris2022') {
        await count('#irisStages button', 14);
      } else if (hash === 'course') {
        await count('#courseIndex [data-topic]', 9);
      } else if (hash === 'course/10') {
        await visible('#courseDev');
      } else if (page === 'course') {
        const id = hash.slice(7);
        await visible('#task-' + id + 'a');
        await visible('#task-' + id + 'b');
        if (id === '01' || id === '05') await visible('#courseBody svg');
        if (id === '09') await visible('#courseStarter');
      } else if (page === 'control') {
        if (online) {
          await visible('#connection[data-state=online]');
          await visible('#instancePanel:is([data-state=empty],[data-state=ready])');
          await visible('#submitRun');
        } else {
          await visible('#archiveOnly');
          assert.ok(!await find('#dispatch').isVisible());
        }
      } else if (page === 'servers') {
        await visible(online ? '#serverStatus:is([data-state=ready],[data-state=empty])' :
          '#serverStatus[data-state=off]');
      }
      const links = await find('a[href^="#"]:visible').evaluateAll(nodes => nodes.map(a => a.hash.slice(1)));
      assert.deepEqual(links.filter(link => missing.includes(routePage(link))), [], 'Links to omitted sections');
      assert.ok(!await find('#warning').isVisible(), 'Portal warning');
      assert.deepEqual(errors, []);
      visits.push({step, hash});
    }
    async function click(selector, hash) {
      step = 'link #' + hash;
      const link = find(selector);
      assert.equal(await link.getAttribute('href'), '#' + hash, selector);
      await link.click();
      await tab.waitForURL(base + '#' + hash);
      await inspect(hash);
    }
    async function typeHash(hash, expected = hash) {
      step = 'address #' + hash;
      await tab.evaluate(value => {
        if (location.hash === '#' + value) return;
        return new Promise(resolve => {
          addEventListener('hashchange', () => requestAnimationFrame(() => resolve()), {once: true});
          location.hash = value;
        });
      }, hash);
      assert.equal(new URL(tab.url()).hash, '#' + expected, step);
      await inspect(expected);
    }

    await tab.goto(base);
    await inspect(landing);
    assert.equal(await find('html').getAttribute('data-dispatch'), online ? 'on' : 'off');
    assert.deepEqual((await find('.page').evaluateAll(nodes => nodes.map(n => n.id))).sort(), [...pages].sort());
    await click(mainLink('help'), 'help');
    await click('#guideComponents', 'components');
    await typeHash('components/PulseLibrary/NPGenerator/Delay');
    if (parts.has('course')) {
      for (const id of ['01', '05', '09', '10']) {
        await click(mainLink('course'), 'course');
        await click(id === '10' ? '#courseDeveloper' : '#courseIndex [data-topic="' + id + '"]', 'course/' + id);
      }
    }
    if (parts.has('publications')) {
      await click(mainLink('fig5'), 'fig5');
      await click('#openSignals', 'fig5-signals');
      await click('#papers [href="#iris2022"]', 'iris2022');
      await click('#papers [href="#research"]', 'research');
      await click('#cableOpen', 'research/topic-110');
    }
    if (parts.has('control')) {
      await click(mainLink('control'), 'control');
      await click('#openServers', 'servers');
    }
    for (const hash of [...pages, ...missing, 'course/01', 'course/10', 'research/topic-110', 'help/fig5-archive']) {
      await typeHash(hash, missing.includes(routePage(hash)) ? landing : hash);
    }
    // Leave the polling view before closing the isolated profile.
    await typeHash('help');
    assert.deepEqual(new Set(counts.keys()), allowed, 'Incomplete resource or API coverage');
    for (const [file, count] of counts) {
      if (file.startsWith('/api/')) continue;
      // The course and the publication can each read the Iris archive once.
      const maximum = file === '/archive/Iris2022.json' && parts.has('course') && parts.has('publications') ? 2 : 1;
      assert.ok(count <= maximum, 'Unexpected repeated download of ' + file);
    }
    assert.deepEqual(errors, []);
    return {ok: true, browser, version: app.version(), parts: [...parts].sort(), workspace, online, landing,
      visits, requests: Object.fromEntries([...counts].sort()), errors};
  } catch (err) {
    throw new Error(step + ': ' + err.message + '\n' + errors.join('\n'), {cause: err});
  } finally {
    await app.close();
  }
}

if (process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href) {
  const {values} = parseArgs({options: {playwright: {type: 'string'}, url: {type: 'string'},
    parts: {type: 'string'}, workspace: {type: 'boolean', default: false},
    browser: {type: 'string', default: 'chromium'}}});
  const list = values.parts?.split(',') ?? [];
  const parts = new Set(list);
  assert.equal(parts.size, list.length, 'Duplicate section');
  console.log(JSON.stringify(await check(values.url, parts, values.workspace, values)));
}
