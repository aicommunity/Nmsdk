"""Two participants, four independent Fig5 experiments on one compute server."""
from base64 import b64decode
from hashlib import sha256
from stat import S_IFMT, S_IFREG
import struct
from uuid import UUID
from zipfile import ZipFile

from playwright.sync_api import expect

from browser_network import require
from network_shared import snapshot_bytes, TRACES


def check_zip(path, contents, layout):
    # Read in memory, never extract paths from a downloaded archive.
    links = {"ModelFileName": "Model_00.xml", "ParametersFileName": "Parameters_00.xml",
             "InterfaceFileName": "Interface.xml"}
    if layout == "nested":
        links = {k: ("View/" if k == "InterfaceFileName" else "Data/") + v for k, v in links.items()}
    expected_names = sorted(["README.md", "project.ini", *links.values()])
    require(layout in ("files", "nested") and sorted(contents) == expected_names, "Wrong requested layout")
    with ZipFile(path) as archive:
        require(archive.namelist() == expected_names, "Unexpected ZIP names or order")
        for entry in archive.infolist():
            expected = contents[entry.filename]
            require(entry.orig_filename == entry.filename and S_IFMT(entry.external_attr >> 16) in (0, S_IFREG)
                    and entry.file_size == len(expected) and b'\r' not in expected and archive.read(entry) == expected,
                    "Wrong ZIP data for " + entry.filename)
        project = archive.read("project.ini")
        for field, name in links.items():
            require(project.count(f"<{field}>{name}</{field}>".encode()) == 1, "Wrong path to " + name)
    return expected_names


def measurements(reply, row):
    body = reply.json()
    require(reply.status == 200 and body['ok'] and all(body[k] == row[k] for k in (
        'owner', 'id', 'ns', 'receiptSha256')), "Wrong result identity")
    trace = b64decode(body["trace"], validate=True)
    require(len(trace) == 3200 * 72 and sha256(trace).hexdigest() == body["traceSha256"], "Wrong result bytes")
    return body["traceSha256"], list(struct.iter_unpack("<9d", trace))


class Participant:
    def __init__(self, page, url, output, server="win"):
        self.page, self.find, self.output = page, page.locator, output
        self.browser = page.context.browser.browser_type.name
        self.home = url.rstrip("/") + "/"
        self.endpoint = self.home + "api/servers"
        self.errors, self.posts, self.shots, self.downloads = [], [], [], []
        self.rejected_downloads = 0
        self.profile = None
        self.server = server
        self.listen()

    def listen(self):
        self.page.on("pageerror", self.error)
        self.page.on("request", self.request)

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
        require(reply.status == 200 and body['ok'] and body['server'] == self.server, body)
        if self.profile:
            require(body['binding'] == self.profile['binding'], "Changed binding")
        return reply.request.post_data_json, body

    def open(self):
        self.page.goto(self.home + '#servers')
        self.find('#serverSelect').select_option(self.server)
        _, profile = self.response('inspectServer', '#inspectServer')
        require(profile['compatible'] and (self.profile is None or profile == self.profile), "Profile changed on re-entry")
        self.profile = profile
        self.owner = profile["member"]
        expect(self.find('#openShared')).to_be_visible()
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

    def preserve(self, name, raw):
        if self.output:
            folder = self.output / self.browser / self.owner
            folder.mkdir(parents=True, exist_ok=True)
            with (folder / name).open('xb') as f:
                require(f.write(raw) == len(raw), "Short browser evidence write")
        return sha256(raw).hexdigest()

    def interrupt_download(self, run, error):
        """One synthetic read refusal against a real, completed experiment."""
        first = len(self.posts)
        downloads = []

        def interrupt(route):
            if route.request.method == 'POST' and route.request.post_data_json['action'] == 'projectSnapshot':
                route.fulfill(status=409, json=dict(ok=False, error=error))
            else:
                route.fallback()

        capture = downloads.append
        self.page.on('download', capture)
        self.page.route(self.endpoint, interrupt)
        button = self.row(run).locator('[data-action="snapshot"]')
        try:
            button.press('Enter')
            expect(self.find('#sharedReport')).to_contain_text('Не удалось получить модель')
            expect(self.find('#sharedStatus')).not_to_have_attribute('data-state', 'busy')
            if error == 'result_unavailable':
                expect(self.find('#sharedStart')).to_be_enabled()
                expect(button).to_be_enabled()
            else:
                expect(self.find('#sharedStart')).to_be_disabled()
                expect(button).to_be_disabled()
                expect(self.row(run).locator('[data-action="repeat"]')).to_be_disabled()
                if error == 'server_changed':
                    expect(self.find('#sharedRefresh')).to_be_disabled()
                    expect(self.find('#sharedConnection')).to_contain_text('повторите проверку совместимости')
                else:
                    expect(self.find('#sharedRefresh')).to_be_enabled()
                    expect(self.find('#sharedConnection')).to_contain_text('Обновить список')
            require(not downloads and self.posts[first:] == [dict(
                action='projectSnapshot', server=self.server, binding=self.profile['binding'],
                owner=run['owner'], id=run['id'], receiptSha256=run['receiptSha256'])],
                'Unexpected download, request or retry')
            self.rejected_downloads += 1
        finally:
            self.page.unroute(self.endpoint, interrupt)
            self.page.remove_listener('download', capture)
        if error == 'server_changed':
            self.find('#sharedLeave').press('Enter')
            rows = self.open()
        elif error == 'server_timeout':
            _, listing = self.response('projectRuns', '#sharedRefresh')
            rows = listing['runs']
        else:
            return
        expect(button).to_be_enabled()
        require(len(rows) == 4 and any(r['id'] == run['id'] and r['receiptSha256'] == run['receiptSha256']
                                       for r in rows), 'Recovery changed the calculation or receipt')

    def download(self, run, layout):
        row = self.observe(run, 'completed')
        observed = dict(run, state=row.get_attribute('data-state'), ticks=int(row.get_attribute('data-ticks')))
        link = dict(server=self.server, binding=self.profile['binding'])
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
            names = check_zip(download.path(), contents, layout)
            archive = self.preserve(name, download.path().read_bytes())
            expect(self.find('#sharedReport')).to_contain_text('Data и View' if layout == 'nested' else 'в одной папке')
            self.downloads.append(dict(reader=self.owner, owner=run['owner'], id=run['id'], ns=run['ns'],
                                       layout=layout, names=names, archiveSha256=archive,
                                       name=name, filesSha256=body['filesSha256'], receiptSha256=run['receiptSha256']))
        finally:
            download.delete()

    def start(self, ns, paused=False, parent=None, transfer=None):
        count = len(self.writes())
        checkbox = self.find('#sharedTransfer')
        layout = self.find('#sharedLayout')
        if transfer:
            if not parent:
                expect(checkbox).not_to_be_checked()
                expect(layout).to_be_hidden()
                checkbox.press('Space')
                checkbox.press('Tab')
                expect(layout).to_be_focused()
                expect(layout).to_have_value('files')
            expect(checkbox).to_be_checked()
            layout.select_option(transfer)
            expect(layout).to_have_value(transfer)
        else:
            expect(checkbox).not_to_be_checked()
            expect(layout).to_be_hidden()
        if parent:
            self.row(parent).locator('[data-action="repeat"]').press('Enter')
        else:
            self.find('#sharedNs').select_option(str(ns))
            self.find('#sharedPaused').set_checked(paused)
            self.find('#sharedStart').press('Enter')
        expect(self.find('#sharedBack')).to_be_focused()
        expect(self.find('#sharedSummary')).to_contain_text(f'{ns} сегмента')
        description = {None: 'изменить копию на сервере', 'files': 'пять файлов в одной папке',
                       'nested': 'пять файлов с папками Data и View'}
        expect(self.find('#sharedSummary')).to_contain_text(description[transfer])
        require(count == len(self.writes()), "Submission before explicit confirmation")
        params = dict(ns=ns, paused=paused, parentOwner=parent['owner'] if parent else "",
                      parentRun=parent['id'] if parent else "", parentReceiptSha256=parent["receiptSha256"] if parent else "")
        if parent:
            expect(self.find('#sharedSummary')).to_contain_text(parent['id'])
        cmd, result = self.response('projectStart', '#sharedAccept')
        expected = dict(params, action='projectStart', server=self.server, binding=self.profile['binding'],
                        command=cmd['command'])
        if transfer:
            expected['transfer'] = transfer
        require(cmd == expected, cmd)
        run = dict(**params, owner=self.owner, id=result['id'])
        self.observe(run, 'paused' if paused else 'completed')
        return run

    def compare(self, a, b, *, interrupt_second=False):
        for run in (a, b):
            self.observe(run, 'completed')
            self.row(run).locator('[data-action="pick"]').press('Enter')
        if interrupt_second:
            reads = []

            def timeout(route):
                if route.request.method == 'POST' and route.request.post_data_json['action'] == 'projectResult':
                    reads.append(route.request.post_data_json['id'])
                    if len(reads) == 2:
                        route.fulfill(status=409, json=dict(ok=False, error='server_timeout'))
                        return
                route.fallback()

            self.page.route(self.endpoint, timeout)
            try:
                self.find('#sharedCompare').press('Enter')
                expect(self.find('#sharedReport')).to_contain_text('Сервер не ответил вовремя', timeout=35000)
                expect(self.find('#sharedComparison')).to_be_hidden()
                expect(self.find('#sharedCompare')).to_be_disabled()
                require(reads == [a['id'], b['id']], 'Wrong pair before timeout')
            finally:
                self.page.unroute(self.endpoint, timeout)
            self.response('projectRuns', '#sharedRefresh')
            expect(self.find('#sharedCompare')).to_be_enabled()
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
        for run, reply in zip((a, b), responses):
            data = b64decode(reply.json()['trace'], validate=True)
            require(self.preserve("trace-" + run["id"] + ".bin", data) == TRACES[run['ns']],
                    "Server comparison did not return the approved Fig5 measurement")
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
        require(sum(r['action'] == 'projectSnapshot' for r in self.posts) == len(self.downloads) + self.rejected_downloads,
                "Unexpected snapshot request")
        require([r['action'] for r in self.writes()] == actions, "Unexpected mutation or automatic retry")
        for r in self.posts:
            require(r['server'] == self.server and (r['action'] == 'inspectServer' or
                    r['binding'] == self.profile['binding']), "Unexpected target")
            if r['action'] in ('projectResume', 'projectCancel', 'projectPause'):
                require(r['owner'] == self.owner, "Controlled a colleague's experiment")


def resume_while_edited(one, project, paused, peer):
    """Refuse a fresh submission, but keep the accepted run usable until the source is restored."""
    # Only network_shared.Researcher and Session's disposable client fixture.
    model = project / "Model_00.xml"
    require(project.name == "Fig5" and project.parent.name == "member-" + one.owner and
            (project / "stale.Output.txt").read_bytes() == b"not an input\n" and
            not model.is_symlink() and model.stat().st_nlink == 1, "Expected a private client copy")
    original = model.read_bytes()
    marker = b'<CSNM Class="NArticleNeuron">'
    field = b'<Ns Type="i" PType="257" IoType="17">1</Ns>'
    head, tail = original.split(marker)
    neuron, rest = tail.split(b"</CSNM>")
    require(neuron.count(field) == 1, "Expected the original CSNM.Ns")
    edited = head + marker + neuron.replace(field, field.replace(b">1<", b">3<")) + b"</CSNM>" + rest
    initial, = one.writes()
    try:
        model.write_bytes(edited)
        require(model.read_bytes() == edited, "Local model edit failed")
        # Same controls as the accepted start, but a new UUID. No hidden retransmission.
        one.find('#sharedStart').press('Enter')
        expect(one.find('#sharedBack')).to_be_focused()
        require(one.writes() == [initial], "Submitted before confirmation")
        with one.page.expect_response(lambda r: r.url == one.endpoint and r.request.method == 'POST'
                                      and r.request.post_data_json['action'] == 'projectStart', timeout=35000) as event:
            one.find('#sharedAccept').press('Enter')
        reply = event.value
        rejected = reply.request.post_data_json
        require(rejected['command'] != initial['command'] and rejected == dict(initial, command=rejected['command']),
                "Wrong new submission after editing")
        require(reply.status == 409 and reply.json() == dict(ok=False, error='local_project_changed'),
                "Expected a definite local refusal")
        status = one.find('#sharedStatus')
        expect(status).to_have_attribute('data-state', 'error')
        expect(status).to_contain_text('Локальная копия Fig5')
        expect(one.find('#sharedRecovery')).to_be_hidden()
        expect(one.find('#sharedRefresh')).to_be_enabled(timeout=35000)
        # A failed poll must freeze controls until an explicit, bound read succeeds.
        failures = []

        def unavailable(route):
            if route.request.method == 'POST' and route.request.post_data_json['action'] == 'projectRuns':
                failures.append(route.request.post_data_json)
                route.fulfill(status=409, json=dict(ok=False, error='server_unavailable'))
            else:
                route.fallback()

        one.page.route(one.endpoint, unavailable)
        try:
            one.find('#sharedRefresh').press('Enter')
            expect(one.find('#sharedConnection')).to_contain_text('Сервер недоступен')
            expect(one.find('#sharedStart')).to_be_disabled()
            expect(one.find('[data-action="projectResume"]:visible')).to_be_disabled()
            expect(one.find('#sharedRefresh')).to_be_enabled()
        finally:
            one.page.unroute(one.endpoint, unavailable)
        retry, listing = one.response('projectRuns', '#sharedRefresh')
        require(failures == [retry] and retry['binding'] == one.profile['binding'],
                "Recovery changed server or retried automatically")
        require(listing['total'] == len(listing['runs']) == 2 and
                {(r['owner'], r['id'], r['state'], r['ticks']) for r in listing['runs']} ==
                {(one.owner, paused['id'], 'paused', 0), (peer['owner'], peer['id'], 'completed', 3200)},
                "Local edit changed the history or created an extra calculation")
        one.observe(peer, 'completed')
        row = one.observe(paused, 'paused')
        resume = row.locator('[data-action="projectResume"]')
        expect(resume).to_be_enabled(timeout=35000)
        cmd, result = one.response('projectResume', resume)
        require(cmd['owner'] == one.owner and cmd['id'] == result['id'] == paused['id'], "Wrong resume target")
        one.observe(paused, 'completed')
        require(model.read_bytes() == edited, "Resuming overwrote the local edit")
    finally:
        model.write_bytes(original)
    restored = model.read_bytes()
    require(restored == original, "Did not restore client model")
    return dict(rejected=rejected, status=reply.status, error=reply.json()['error'], total=listing['total'],
                retriedList=True, resumed=paused['id'], receiptSha256=paused['receiptSha256'],
                originalSha256=sha256(original).hexdigest(), editedSha256=sha256(edited).hexdigest(),
                restoredSha256=sha256(restored).hexdigest())


def exercise(first, second, url1, url2, output, *, project):
    """Run on a fresh two-member server and leave all four experiments available."""
    one, two = Participant(first, url1, output), Participant(second, url2, output)
    try:
        require(not one.open(), "Expected an empty shared project")
        a = one.start(2, paused=True, transfer='nested')
        one.shot("paused", 320)
        two.open()
        require(one.owner != two.owner and all(one.profile[k] == two.profile[k] for k in
                ('machine', 'engineSha256', 'profileSha256', 'projectSha256')), "Wrong participants or machine")
        two.observe(a, 'paused')
        b = two.start(3, transfer='nested')
        two.observe(a, 'paused')
        one.observe(a, 'paused')
        local_edit = resume_while_edited(one, project, a, b)
        two.response('projectRuns', '#sharedRefresh')
        comparison = one.compare(a, b, interrupt_second=True)
        require(comparison == two.compare(a, b), "Participants disagree on this pair")
        one.shot("pair", 320)
        two.shot("pair", 1280)
        c = one.start(3, parent=b, transfer='files')
        d = two.start(2, parent=a, transfer='files')
        runs = [a, b, c, d]
        require(len({r['id'] for r in runs}) == 4, 'Expected independent runs')
        for person in (one, two):
            person.find('#sharedLeave').press('Enter')
            expect(person.find('#sharedProject')).to_be_hidden()
            require(len(person.open()) == 4, 'Unexpected run count after re-entry')
            expect(person.find('#sharedTransfer')).not_to_be_checked()
            expect(person.find('#sharedLayout')).to_be_hidden()
            if person is one:
                for error in ('result_unavailable', 'server_timeout', 'server_changed'):
                    person.interrupt_download(b, error)
            for run in runs:
                person.download(run, 'files' if run['parentRun'] else 'nested')
        one.shot('reentry', 1280)
        # A change in the server binding still requires a new inspection.
        def changed(route):
            if route.request.method == 'POST' and route.request.post_data_json['action'] == 'projectRuns':
                route.fulfill(status=409, json=dict(ok=False, error='server_changed'))
            else:
                route.fallback()

        one.page.route(one.endpoint, changed)
        try:
            one.find('#sharedRefresh').press('Enter')
            expect(one.find('#sharedConnection')).to_contain_text('Настройки сервера изменились')
            expect(one.find('#sharedRefresh')).to_be_disabled()
            expect(one.find('#sharedStart')).to_be_disabled()
        finally:
            one.page.unroute(one.endpoint, changed)
        one.check(['projectStart', 'projectStart', 'projectResume', 'projectStart'])
        two.check(['projectStart', 'projectStart'])
        writes = one.writes() + two.writes()
        uuids = [r['command'] for r in writes]
        require(len(set(uuids)) == 6 and all(str(UUID(x)) == x and UUID(x).int for x in uuids), 'Repeated UUID')
        require(writes[1] == local_edit['rejected'], 'Unexpected rejected submission')
        # Preserve the accepted five-command transcript. Keep the refusal separately.
        accepted = writes[:1] + writes[2:]
        return dict(status='passed', browser=one.browser, runs=runs, comparison=comparison,
                    downloads=one.downloads + two.downloads, commands=accepted, localEdit=local_edit,
                    screenshots=one.shots + two.shots)
    finally:
        one.close()
        two.close()
