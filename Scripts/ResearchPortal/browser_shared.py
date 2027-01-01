"""Two participants, four independent Fig5 experiments on one compute server."""
from base64 import b64decode
from hashlib import sha256
from stat import S_IFMT, S_IFREG
import struct
from uuid import UUID
from zipfile import ZipFile

from playwright.sync_api import expect

from browser_network import require
from network_shared import snapshot_bytes


def check_zip(path, contents):
    # Read in memory, never extract paths from a downloaded archive.
    with ZipFile(path) as archive:
        require(sorted(archive.namelist()) == sorted(contents), "Unexpected or duplicate ZIP entries")
        for entry in archive.infolist():
            expected = contents[entry.filename]
            require(entry.orig_filename == entry.filename and S_IFMT(entry.external_attr >> 16) in (0, S_IFREG)
                    and entry.file_size == len(expected) and b'\r' not in expected and archive.read(entry) == expected,
                    "Wrong ZIP data for " + entry.filename)


def measurements(reply, row):
    body = reply.json()
    require(reply.status == 200 and body['ok'] and all(body[k] == row[k] for k in (
        'owner', 'id', 'ns', 'receiptSha256')), "Wrong result identity")
    trace = b64decode(body["trace"], validate=True)
    require(len(trace) == 3200 * 72 and sha256(trace).hexdigest() == body["traceSha256"], "Wrong result bytes")
    return body["traceSha256"], list(struct.iter_unpack("<9d", trace))


class Participant:
    def __init__(self, page, url, output):
        self.page, self.find, self.output = page, page.locator, output
        self.browser = page.context.browser.browser_type.name
        self.home = url.rstrip("/") + "/"
        self.endpoint = self.home + "api/servers"
        self.errors, self.posts, self.shots, self.downloads = [], [], [], []
        self.profile = None
        page.on("pageerror", self.error)
        page.on("request", self.request)

    def close(self):
        self.page.remove_listener("pageerror", self.error)
        self.page.remove_listener("request", self.request)

    def error(self, item):
        self.errors.append(str(item))

    def request(self, req):
        if not req.url.startswith(self.home):
            self.errors.append("Unexpected request outside the local portal")
        if req.method == "POST":
            if req.url != self.endpoint or req.headers.get("x-neuromodeler") != "portal":
                self.errors.append("Wrong POST destination or header")
            else:
                self.posts.append(req.post_data_json)

    def response(self, action, selector):
        with self.page.expect_response(lambda r: r.url == self.endpoint and r.request.method == 'POST'
                                       and r.request.post_data_json['action'] == action, timeout=35000) as event:
            button = self.find(selector) if isinstance(selector, str) else selector
            button.press("Enter")
        reply = event.value
        body = reply.json()
        require(reply.status == 200 and body['ok'] and body['server'] == 'win', body)
        if self.profile:
            require(body['binding'] == self.profile['binding'], "Changed binding")
        return reply.request.post_data_json, body

    def open(self):
        self.page.goto(self.home + '#servers')
        self.find('#serverSelect').select_option('win')
        _, profile = self.response('inspectServer', '#inspectServer')
        require(profile['compatible'] and (self.profile is None or profile == self.profile), "Profile changed on re-entry")
        self.profile = profile
        self.owner = profile["member"]
        _, runs = self.response('projectRuns', '#openShared')
        expect(self.find('#sharedStart')).to_be_enabled(timeout=35000)
        expect(self.find('#sharedAddress')).to_contain_text(self.owner)
        return runs["runs"]

    def row(self, run):
        return self.find(f'#sharedRuns li[data-owner="{run["owner"]}"][data-id="{run["id"]}"]')

    def observe(self, run, state):
        row = self.row(run)
        expect(row).to_have_attribute("data-state", state, timeout=90000)
        expect(row).to_have_attribute("data-ticks", "3200" if state == "completed" else "0")
        expect(row).to_have_attribute("data-ns", str(run['ns']))
        for suffix, field in (("parent-run", "parentRun"), ("parent-owner", "parentOwner"),
                              ("parent-receipt-sha256", "parentReceiptSha256")):
            expect(row).to_have_attribute("data-" + suffix, run[field])
        if run['owner'] != self.owner:
            for action in ('projectPause', 'projectResume', 'projectCancel'):
                expect(row.locator(f'[data-action="{action}"]')).to_be_hidden()
        if state == "completed":
            receipt = row.get_attribute('data-receipt-sha256')
            require(len(receipt) == 64 and run.get("receiptSha256", receipt) == receipt, "Wrong receipt")
            run['receiptSha256'] = receipt
        else:
            expect(row.locator('[data-action="snapshot"]')).to_be_hidden()
        return row

    def download(self, run):
        row = self.observe(run, 'completed')
        observed = dict(run, state=row.get_attribute('data-state'), ticks=int(row.get_attribute('data-ticks')))
        link = dict(server='win', binding=self.profile['binding'])
        request = dict(link, action='projectSnapshot', owner=run['owner'], id=run['id'],
                       receiptSha256=run['receiptSha256'])
        name = f"Fig5-Ns{run['ns']}-{run['id']}.zip"
        button = row.locator('[data-action="snapshot"]')
        expect(button).to_be_enabled(timeout=35000)
        with self.page.expect_download(timeout=35000) as event:
            cmd, body = self.response('projectSnapshot', button)
        download = event.value
        try:
            require(cmd == request and download.suggested_filename == name and download.failure() is None,
                    "Wrong snapshot request or download name")
            contents = snapshot_bytes(body, link, observed)
            check_zip(download.path(), contents)
            self.downloads.append(dict(reader=self.owner, owner=run['owner'], id=run['id'], ns=run['ns'],
                                       name=name, filesSha256=body['filesSha256'], receiptSha256=run['receiptSha256']))
        finally:
            download.delete()

    def start(self, ns, paused=False, parent=None, transfer=False):
        count = len(self.writes())
        if transfer:
            checkbox = self.find('#sharedTransfer')
            if not parent:
                expect(checkbox).not_to_be_checked()
                checkbox.set_checked(True)
            expect(checkbox).to_be_checked()
        if parent:
            self.row(parent).locator('[data-action="repeat"]').press('Enter')
        else:
            self.find('#sharedNs').select_option(str(ns))
            self.find('#sharedPaused').set_checked(paused)
            self.find('#sharedStart').press('Enter')
        expect(self.find('#sharedBack')).to_be_focused()
        expect(self.find('#sharedSummary')).to_contain_text(f'{ns} сегмента')
        require(count == len(self.writes()), "Submission before explicit confirmation")
        params = dict(ns=ns, paused=paused, parentOwner=parent['owner'] if parent else "",
                      parentRun=parent['id'] if parent else "", parentReceiptSha256=parent["receiptSha256"] if parent else "")
        if parent:
            expect(self.find('#sharedSummary')).to_contain_text(parent['id'])
        cmd, result = self.response('projectStart', '#sharedAccept')
        expected = dict(params, action='projectStart', server='win', binding=self.profile['binding'],
                        command=cmd['command'])
        if transfer:
            expected['transfer'] = 'files'
        require(cmd == expected, cmd)
        run = dict(**params, owner=self.owner, id=result['id'])
        self.observe(run, 'paused' if paused else 'completed')
        return run

    def compare(self, a, b):
        for run in (a, b):
            self.observe(run, 'completed')
            self.row(run).locator('[data-action="pick"]').press('Enter')
        responses = []

        def capture(reply):
            if (reply.url == self.endpoint and reply.request.method == 'POST' and
                    reply.request.post_data_json['action'] == 'projectResult'):
                responses.append(reply)
        self.page.on('response', capture)
        try:
            self.find('#sharedCompare').press('Enter')
            area = self.find('#sharedComparison')
            expect(area).to_be_visible(timeout=70000)
        finally:
            self.page.remove_listener('response', capture)
        require(len(responses) == 2, "Expected two pinned results")
        (ha, left), (hb, right) = [measurements(reply, run) for reply, run in zip(responses, (a, b))]
        differences = [abs(x[2] - y[2]) for x, y in zip(left, right)]
        maximum, tick = max(differences), differences.index(max(differences))
        require(maximum > 0 and all(x[:2] == y[:2] and x[5:] == y[5:] for x, y in zip(left, right)),
                "Expected a change in CSNM only")
        for field, value in (("a", ha), ("b", hb), ("peak", str(tick)), ("iaf", "true"), ("identical", "false")):
            expect(area).to_have_attribute('data-' + field, value)
        require(float(area.get_attribute('data-maximum')) == maximum, "Incorrect measured difference")
        expect(self.find('#sharedTime')).to_have_text(f"{(tick+1)/8:.3f} мс".replace('.', ','))
        expect(self.find('#sharedPlot .signal')).to_have_count(2)
        expect(self.find('#sharedPlot')).to_contain_text("Время, мс")
        expect(self.find('#sharedPlot')).to_contain_text("Усл. ед.")
        expect(self.find('#sharedFinding')).to_contain_text("Все три выхода IaF совпали")
        self.find('#sharedComparison [data-scale=window]').press('Enter')
        self.find('#sharedSample').press('Home')
        expect(self.find('#sharedTime')).to_have_text("105,000 мс")
        for field, rows in (('A', left), ('B', right)):
            value = f"{rows[839][2]:.8f}".replace('.', ',').replace('-', '−')
            expect(self.find('#shared' + field)).to_have_text(value)
        self.find('#sharedComparison [data-scale=all]').press('Enter')
        return dict(first=ha, second=hb, maximum=maximum, tick=tick, timeMs=(tick+1)/8)

    def shot(self, stage, width):
        self.page.set_viewport_size(dict(width=width, height=840))
        require(self.page.evaluate("""() => document.documentElement.scrollWidth <= innerWidth &&
            [...document.querySelectorAll('#sharedProject :is(button,input,svg,select,p,h2,h3,small,strong)')].every(e=>{
              const r=e.getBoundingClientRect();
              return !r.width || (r.left>=0 && r.right<=innerWidth+1 && (!e.clientWidth || e.scrollWidth<=e.clientWidth+1));
            })"""), f"Overflow at {width}px")
        if self.output:
            self.output.mkdir(exist_ok=True, parents=True)
            name = f"{self.browser}-shared-{stage}-{width}.png"
            self.page.screenshot(path=str(self.output / name), full_page=True)
            self.shots.append(name)

    def writes(self):
        return [r for r in self.posts if r['action'] not in
                ('inspectServer', 'projectRuns', 'projectResult', 'projectLookup', 'projectSnapshot')]

    def check(self, actions):
        require(not self.errors, self.errors)
        require(sum(r['action'] == 'projectSnapshot' for r in self.posts) == len(self.downloads),
                "Unexpected snapshot request")
        require([r['action'] for r in self.writes()] == actions, "Unexpected mutation or automatic retry")
        for r in self.posts:
            require(r['server'] == 'win' and (r['action'] == 'inspectServer' or
                    r['binding'] == self.profile['binding']), "Unexpected target")
            if r['action'] in ('projectResume', 'projectCancel', 'projectPause'):
                require(r['owner'] == self.owner, "Controlled a colleague's experiment")


def exercise(first, second, url1, url2, output):
    """Run on a fresh two-member server and leave all four experiments available."""
    one, two = Participant(first, url1, output), Participant(second, url2, output)
    try:
        require(not one.open(), "Expected an empty shared project")
        a = one.start(2, paused=True, transfer=True)
        one.shot("paused", 320)
        two.open()
        require(one.owner != two.owner and all(one.profile[k] == two.profile[k] for k in
                ('machine', 'engineSha256', 'profileSha256', 'projectSha256')), "Wrong participants or machine")
        two.observe(a, 'paused')
        b = two.start(3, transfer=True)
        two.observe(a, 'paused')
        one.observe(a, 'paused')
        cmd, reply = one.response('projectResume', '#sharedRuns button[data-action=projectResume]:visible')
        require(cmd['id'] == reply['id'] == a['id'], 'Wrong resume target')
        one.observe(a, 'completed')
        one.observe(b, 'completed')
        two.response('projectRuns', '#sharedRefresh')
        comparison = one.compare(a, b)
        require(comparison == two.compare(a, b), "Participants disagree on this pair")
        one.shot("pair", 320)
        two.shot("pair", 1280)
        c = one.start(3, parent=b, transfer=True)
        d = two.start(2, parent=a, transfer=True)
        runs = [a, b, c, d]
        require(len({r['id'] for r in runs}) == 4, 'Expected independent runs')
        for person in (one, two):
            person.find('#sharedLeave').press('Enter')
            expect(person.find('#sharedProject')).to_be_hidden()
            require(len(person.open()) == 4, 'Unexpected run count after re-entry')
            for run in runs:
                person.download(run)
        one.shot('reentry', 1280)
        one.check(['projectStart', 'projectResume', 'projectStart'])
        two.check(['projectStart', 'projectStart'])
        uuids = [r['command'] for r in one.writes() + two.writes()]
        require(len(set(uuids)) == 5 and all(str(UUID(x)) == x and UUID(x).int for x in uuids), 'Repeated UUID')
        return dict(status='passed', browser=one.browser, runs=runs, comparison=comparison,
                    downloads=one.downloads + two.downloads, commands=one.writes() + two.writes(),
                    screenshots=one.shots + two.shots)
    finally:
        one.close()
        two.close()
