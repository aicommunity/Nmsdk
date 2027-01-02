"""Verify explicit server selection against a running portal. No calculation is submitted."""
from urllib.parse import urlsplit

from playwright.sync_api import expect


def require(ok, message):
    if not ok:
        raise AssertionError(message)


def exercise(page, url, output):
    """Use a fresh synchronous Playwright page with win, partial and absent profiles."""
    titles = {"win": "Проект 01", "partial": "Без компонента", "absent": "Недоступный"}
    browser = page.context.browser.browser_type.name
    address = url.rstrip("/") + "/"
    endpoint = address + "api/servers"
    shots, posts, errors, gets = [], [], [], []
    find = page.locator
    picker, button = find("#serverSelect"), find("#inspectServer")
    status, result = find("#serverStatus"), find("#serverResult")

    def monitor(request):
        if not request.url.startswith(address):
            errors.append("Unexpected request outside the local portal")
        elif request.method == "POST":
            posts.append(request.post_data_json)
            if request.url != endpoint or request.headers.get("x-neuromodeler") != "portal":
                errors.append("Unexpected submission")
        elif urlsplit(request.url).path == "/api/servers":
            gets.append(request.method)

    def failure(error):
        errors.append(str(error))

    def shot(name, width):
        page.set_viewport_size({"width": width, "height": 840})
        require(page.evaluate("""() => document.documentElement.scrollWidth <= innerWidth &&
            [...document.querySelectorAll('#servers :is(select,button,summary,h1,h2,h3,p,dd,a)')].every(e=>{
                const r=e.getBoundingClientRect();
                return !r.width || (r.left>=0 && r.right<=innerWidth+1 &&
                    (!e.clientWidth || e.scrollWidth<=e.clientWidth+1));
            })"""), f"Clipped server information at {width}px")
        if output:
            output.mkdir(exist_ok=True, parents=True)
            path = output / f"{browser}-servers-{name}-{width}.png"
            page.screenshot(path=str(path), full_page=True)
            shots.append(path.name)

    def choose(key):
        count = len(posts)
        picker.select_option(key)
        expect(status).to_have_attribute("data-state", "ready")
        expect(result).to_be_hidden()
        expect(find("#serverBinding")).to_have_text("")
        expect(button).to_be_enabled()
        require(len(posts) == count, "Selection contacted a server")

    def inspect(key, state):
        choose(key)
        picker.focus()
        page.keyboard.press("Tab")
        expect(button).to_be_focused()
        count = len(posts)
        with page.expect_response(lambda r: r.url == endpoint and r.request.method == "POST",
                                  timeout=35000) as response:
            page.keyboard.press("Enter")
        reply = response.value
        data = reply.json()
        require(posts[count:] == [{"action": "inspectServer", "server": key}], "Wrong or repeated inspection")
        expect(status).to_have_attribute("data-state", state)
        expect(status).to_contain_text(titles[key])
        if state == "error":
            require(not reply.ok and data["error"] in ("server_unavailable", "server_timeout"), data)
            expect(result).to_be_hidden()
            expect(status).to_have_attribute("data-error", data["error"])
            return data
        require(reply.ok and data["ok"] and data["server"] == key and
                data["compatible"] == (state == "compatible"), data)
        expect(result).to_be_visible()
        expect(result).to_have_attribute("data-server", key)
        expect(find("#serverName")).to_have_text(titles[key])
        expect(find("#serverPlatform")).to_have_text(f"{data['platform']} · Qt {data['qt']}")
        expect(find("#serverDetails summary")).to_be_visible()
        find("#serverDetails summary").press("Enter")
        for field, attr in (("Machine", "machine"), ("Member", "member"), ("Binding", "binding"),
                            ("Engine", "engineSha256"), ("Profile", "profileSha256"),
                            ("Project", "projectSha256"), ("Id", "server")):
            label = find("#server" + field)
            expect(label).to_be_visible()
            expect(label).to_have_text(data[attr])
        return data

    page.on("pageerror", failure)
    page.on("request", monitor)
    try:
        page.set_viewport_size({"width": 320, "height": 840})
        page.goto(address + "#control")
        expect(find("#openServers")).to_be_visible()
        require(not gets and not posts, "Control opened a server connection")
        find("#openServers").press("Enter")
        expect(page).to_have_url(address + "#servers")
        expect(find("#serversTitle")).to_be_visible()
        expect(find("#control")).to_be_hidden()
        expect(picker).to_be_visible()
        expect(picker).to_have_value("")
        expect(button).to_be_disabled()
        options = picker.evaluate("e=>Object.fromEntries([...e.options].slice(1).map(o=>[o.value,o.text]))")
        require(options == titles and gets == ["GET"] and not posts, "Wrong list or automatic inspection")
        shot("selection", 320)
        ready = inspect("win", "compatible")
        require(ready["missing"] == [], ready)
        expect(find("#serverMissing")).to_be_hidden()
        shot("compatible", 1280)
        shot("compatible", 320)
        partial = inspect("partial", "incompatible")
        require(partial["missing"] == ["NArticleNeuron"], partial)
        expect(find("#serverMissing li")).to_have_count(1)
        expect(find("#serverMissing")).to_contain_text("NArticleNeuron")
        shot("missing", 320)
        absent = inspect("absent", "error")
        shot("unavailable", 960)
        require(len(posts) == 3, "Unexpected number of remote checks")

        # A regular inspection does not award a skill. The second request is
        # explicit, and the same computer must not qualify even with consent.
        ready = inspect("win", "compatible")
        find("#courseServer summary").click()
        find("#courseSeparate").check()
        find("#courseMachine").fill(ready["machine"]+"0")
        find("#courseInspect").click()
        expect(find("#courseServerNote")).to_contain_text("Сверьте номер")
        require(len(posts) == 4, "Wrong machine triggered a request")
        find("#courseMachine").fill(ready["machine"])
        find("#courseInspect").click()
        expect(find("#courseServerNote")).to_contain_text("Отдельный сетевой адрес не подтверждён")
        shot("same-machine", 320)
        require(posts[4:] == [dict(action="courseServer",server="win")], "Unexpected preflight")
        require(not page.evaluate("localStorage.getItem('NeuroModeler.course.v1')"), "Local session received credit")
        choose("partial")
        expect(find("#courseServer")).to_be_hidden()
        expect(find("#courseMachine")).to_have_value("")
        expect(find("#courseSeparate")).not_to_be_checked()

        # Negative controls are confined to this page. No additional request reaches the server.
        def substitute(route):
            route.fulfill(json=ready)

        page.route(endpoint, substitute)
        try:
            choose("partial")
            button.press("Enter")
            expect(status).to_have_attribute("data-error", "invalid_server_reply")
            expect(result).to_be_hidden()
        finally:
            page.unroute(endpoint, substitute)
        find("#servers a[href='#control']").press("Enter")
        expect(find("#control")).to_be_visible()
        find("#openServers").press("Enter")
        expect(picker).to_be_visible()
        expect(picker).to_have_value("")
        expect(button).to_be_disabled()
        expect(result).to_be_hidden()
        require(gets == ["GET", "GET"] and len(posts) == 6 and not errors, (gets, posts, errors))
        return {"status": "passed", "browser": browser, "compatible": ready, "partial": partial,
                "absent": absent, "inspections": posts[:3], "syntheticWrongServerRejected": True, "localCourseRejected": True,
                "screenshots": shots}
    finally:
        page.remove_listener("pageerror", failure)
        page.remove_listener("request", monitor)


def exercise_course_lan(page, url, machines, output=None):
    """Use a fresh profile and a preconfigured, independent pair of test computers."""
    import hashlib
    import json

    errors, posts, keys = [], [], []
    def monitor(request):
        if request.method == 'POST':
            posts.append(request.post_data_json)
            if request.url != url+'api/servers':
                errors.append('Unexpected command')
    page.on('pageerror', lambda exc: errors.append(str(exc)))
    page.on('request', monitor)
    page.set_viewport_size({'width': 320, 'height': 850})
    page.goto(url+'#servers')
    q = page.locator
    storage = "JSON.parse(localStorage.getItem('NeuroModeler.course.v1'))?.evidence||[]"
    require(not page.evaluate(storage), 'Expected a clean profile')
    for count, (name, report) in enumerate(machines.items(), 1):
        q('#serverSelect').select_option(name)
        q('#inspectServer').click()
        expect(q('#serverStatus')).to_have_attribute('data-state','compatible')
        expect(q('#serverMachine')).to_have_text(report['machine'])
        q('#courseServer summary').click()
        q('#courseSeparate').check()
        q('#courseMachine').fill(report['machine'])
        require(len(page.evaluate(storage)) == count-1, 'Implicit award')
        q('#courseInspect').click()
        expect(q('#courseServerNote')).to_contain_text('Отметка добавлена')
        records = page.evaluate(storage)
        entry = records[0]
        raw = json.dumps(['course-server/1',name,report['binding'],report['workspaceId']],separators=(',',':'))
        identifier = hashlib.sha256(raw.encode()).hexdigest()
        require(identifier not in keys and entry['runKey'] == identifier, 'Stale server or project')
        keys.append(identifier)
        require(len(records) == count and set(entry) == set('topic skill action interface completedAt runKey proofKey'.split())
                and [entry[k] for k in ('topic','skill','action','interface')] == ['08','network','compatibility','browser'],
                'Wrong evidence context')
        require(page.evaluate('document.documentElement.scrollWidth <= innerWidth'), 'Horizontal overflow')
        q('#courseInspect').click()
        expect(q('#courseServerNote')).to_contain_text('уже записана')
        require(page.evaluate(storage) == records, 'Repeated check duplicated the mark')
        require(posts[-3:] == [dict(action='inspectServer',server=name),dict(action='courseServer',server=name),
                               dict(action='courseServer',server=name)], 'Unexpected query order')
        if output:
            q('#courseServer').screenshot(path=output / f'server-{count:02d}.png')
    page.goto(url+'#course/08')
    expect(q('#coursePractice [data-skill=network]')).to_have_attribute('data-status','verified')
    expect(q('#coursePractice [data-skill=browser]')).to_have_attribute('data-status','pending')
    require(len(posts)==3*len(machines) and not errors,(posts,errors))
    return dict(records=len(keys),requests=len(posts),sessions=keys,errors=errors)
