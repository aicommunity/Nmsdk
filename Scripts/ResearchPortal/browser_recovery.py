"""Explicit recovery of an interrupted shared Fig5 submission in two fresh local portals.

Only the two
selected browser requests are interrupted. No server workspace is modified by
the test outside the normal UI, and both participants retain their coursework.
"""
from hashlib import sha256
import json
from uuid import UUID

from playwright.sync_api import expect

from browser_shared import Participant, require


def personal(person, complete):
    """Make two distinguishable lesson records through the usual exercise."""
    find = person.find
    person.page.goto(person.home + "#fig5")
    expect(find("#cursor")).to_be_enabled()
    expect(find("#count")).to_have_text("0 из 2")
    if complete:
        for index, target in enumerate((913, 924)):
            cursor = find("#cursor")
            for _ in range(target - int(cursor.input_value())):
                cursor.press("ArrowRight")
            expect(cursor).to_have_value(str(target))
            find(f'button[data-mark="{index}"]').press("Enter")
        find("#check").press("Enter")
        expect(find("#feedback")).to_have_attribute("data-ok", "true")
    else:
        find('button[data-mark="1"]').press("Enter")
        expect(find("#count")).to_have_text("1 из 2")
    raw = lesson(person)
    state = json.loads(raw)
    require(state["measure"] is complete and state["marks"] == ([913, 924] if complete else [None, 895]),
            "Unexpected initial exercise state")
    return raw


def lesson(person):
    return person.page.evaluate("localStorage.getItem('NeuroModeler.lesson.fig5.v1')")


def check_personal(person, raw):
    person.page.goto(person.home + "#fig5")
    person.page.reload()
    expect(person.find("#cursor")).to_be_enabled()
    state = json.loads(raw)
    expect(person.find("#count")).to_have_text("2 из 2" if state["measure"] else "1 из 2")
    person.page.goto(person.home + "#course")
    expect(person.find("#skillMeasure")).to_have_text("Подтверждено" if state["measure"] else "Ещё не проверено")
    require(lesson(person) == raw, "Shared experiments changed a private measurement, answer or mark")
    return dict(measured=state["measure"], marks=state["marks"], sha256=sha256(raw.encode()).hexdigest())


def recovery(person, ns, delivered):
    """Drop exactly one request before dispatch or after a real acknowledgement."""
    page, find = person.page, person.find
    find("#sharedNs").select_option(str(ns))
    find("#sharedPaused").set_checked(delivered)
    find("#sharedStart").press("Enter")
    expect(find("#sharedBack")).to_be_focused()
    require(not person.writes(), "Submitted before pressing the confirmation button")
    requests, accepted = [], []

    def start(req):
        return req.url == person.endpoint and req.method == "POST" and req.post_data_json["action"] == "projectStart"

    def interrupt(route):
        if not start(route.request):
            route.fallback()
            return
        requests.append(route.request.post_data_buffer)
        try:
            if delivered and len(requests) == 1:
                reply = route.fetch(max_redirects=0, timeout=30000)
                accepted.append((reply.status, reply.json()))
        finally:
            route.abort("failed")

    page.route(person.endpoint, interrupt)
    try:
        with page.expect_event("requestfailed", predicate=start, timeout=35000):
            find("#sharedAccept").press("Enter")
        expect(find("#sharedStatus")).to_have_attribute("data-state", "unknown", timeout=35000)
        expect(find("#sharedStart")).to_be_disabled()
        expect(find("#sharedLookup")).to_be_enabled()
        expect(find("#sharedRetry")).to_be_hidden()
        require(len(requests) == 1 and len(accepted) == int(delivered), "Unexpected number of delivery attempts")
    finally:
        page.unroute(person.endpoint, interrupt)
    raw = requests[0]
    cmd = json.loads(raw)
    require(cmd == dict(action="projectStart", server=person.server, binding=person.profile["binding"],
                        command=cmd["command"], ns=ns, paused=delivered, parentOwner="", parentRun="",
                        parentReceiptSha256="") and UUID(cmd["command"]).int and str(UUID(cmd["command"])) == cmd["command"],
            "Unexpected submission bytes")
    if delivered:
        status, reply = accepted[0]
        require(status == 200 and reply == dict(ok=True, server=person.server, binding=cmd["binding"], id=reply["id"]),
                "The submission was not accepted before losing the response")
    return raw, accepted[0][1]["id"] if delivered else None


def reload_pending(person, raw, expected_id):
    """No connection to the selected server until inspection, no automatic lookup or replay."""
    page, find = person.page, person.find
    cmd = json.loads(raw)
    first = len(person.posts)
    page.reload()
    expect(find('#serverSelect')).to_be_visible()
    expect(find('#serverSelect')).to_have_value('')
    expect(find('#sharedProject')).to_be_hidden()
    find('#serverSelect').select_option(person.server)
    require(person.posts[first:] == [], "Server contacted without an explicit inspection")
    _, profile = person.response('inspectServer', '#inspectServer')
    require(profile == person.profile, "Reconnect changed the principal, server or binding")
    _, listing = person.response('projectRuns', '#openShared')
    expect(find('#sharedLookup')).to_be_enabled(timeout=35000)
    expect(find('#sharedCommand')).to_contain_text(cmd['command'])
    expect(find('#sharedStatus')).to_have_attribute("data-state", "unknown")
    expect(find('#sharedStart')).to_be_disabled()
    expect(find('#sharedRetry')).to_be_hidden()
    own = [r['id'] for r in listing['runs'] if r['owner'] == person.owner]
    require(own == ([expected_id] if expected_id else []), "Unexpected delivery state at re-entry")
    require([r["action"] for r in person.posts[first:]] == ["inspectServer", "projectRuns"],
            "Automatic lookup or replay on reload")
    lookup = dict(action='projectLookup', server=person.server, binding=cmd['binding'], command=cmd['command'])
    with page.expect_response(lambda r: r.url == person.endpoint and r.request.method == 'POST'
                              and r.request.post_data_json == lookup, timeout=35000) as event:
        find('#sharedLookup').press("Enter")
    response = event.value
    data = response.json()
    require(person.writes() == [cmd], "Duplicate before explicit retry")
    if expected_id:
        require(response.status == 200 and data == dict(ok=True, server=person.server, binding=cmd["binding"], id=expected_id),
                "Lookup returned another experiment")
        run_id = expected_id
    else:
        require(response.status == 409 and data == dict(ok=False, error='unknown_command'),
                "A submission blocked before delivery must remain absent")
        expect(find('#sharedRetry')).to_be_enabled()
        expect(find('#sharedStart')).to_be_disabled()
        expect(find('#sharedStatus')).to_have_attribute("data-state", "unknown")
        person.shot('recovery-missing' if person.server == 'win' else 'recovery-other', 320)
        with page.expect_response(lambda r: r.url == person.endpoint and r.request.method == 'POST'
                                  and r.request.post_data_json['action'] == 'projectStart', timeout=35000) as retried:
            find('#sharedRetry').press("Enter")
        reply = retried.value
        body = reply.json()
        require(reply.request.post_data_buffer == raw and reply.status == 200 and body == dict(
            ok=True, server=person.server, binding=cmd['binding'], id=body['id']), "Retry did not preserve the exact bytes")
        run_id = body["id"]
    expect(find('#sharedStatus')).to_have_attribute("data-state", "accepted", timeout=35000)
    expect(find('#sharedStatus')).to_contain_text(run_id)
    expect(find('#sharedRecovery')).to_be_hidden()
    require([r for r in person.posts if r['action'] == 'projectLookup'] == [lookup], "Unexpected lookup")
    run = dict(owner=person.owner, id=run_id, ns=cmd['ns'], parentRun='', parentOwner='', parentReceiptSha256='')
    person.observe(run, 'paused' if expected_id else 'completed')
    return run, dict(owner=person.owner, command=cmd['command'], id=run_id, lookupStatus=response.status,
                     dropped='response' if expected_id else 'request', bodySha256=sha256(raw).hexdigest(),
                     explicitRetries=0 if expected_id else 1)


def independent_server(person, original):
    """Leave a real unacknowledged start on machine 31 while recovering a different start on 32."""
    person.find('#sharedLeave').press('Enter')
    person.close()
    # Another name for the original machine must not allow a second submission.
    alias = Participant(person.page, person.home, person.output, server="alias")
    try:
        alias.find('#serverSelect').select_option(alias.server)
        _, alias.profile = alias.response('inspectServer', '#inspectServer')
        require(alias.profile['workspaceId'] == person.profile['workspaceId'] and
                alias.profile['binding'] != person.profile['binding'], 'Invalid alias fixture')
        alias.response('projectRuns', '#openShared')
        expect(alias.find('#sharedRefresh')).to_be_enabled()
        expect(alias.find('#sharedStatus')).to_have_attribute('data-state', 'error')
        expect(alias.find('#sharedStart')).to_be_disabled()
        expect(alias.find('#sharedRecovery')).to_be_hidden()
        alias.check([])
        alias.find('#sharedLeave').press('Enter')
    finally:
        alias.close()
    other = Participant(person.page, person.home, person.output, server="other")
    try:
        require(not other.open(), 'Expected an empty independent queue')
        require(other.profile['machine'] == '32' and person.profile['machine'] == '31' and
                other.profile['workspaceId'] != person.profile['workspaceId'] and
                other.owner == person.owner, 'Wrong independent workspace')
        expect(other.find('#sharedRecovery')).to_be_hidden()
        expect(other.find('#sharedCommand')).to_be_empty()
        raw, missing = recovery(other, 3, False)
        require(not missing and json.loads(raw)['command'] != json.loads(original)['command'],
                'Reused the first command on another server')
        run, report = reload_pending(other, raw, None)
        _, listing = other.response('projectRuns', '#sharedRefresh')
        require(listing['total'] == 1 and listing['runs'][0]['id'] == run['id'] and
                listing['runs'][0]['state'] == 'completed', 'Independent run duplicated or lost')
        other.check(['projectStart', 'projectStart'])
        report['screenshots'] = other.shots
        return report
    finally:
        other.close()
        person.listen()


def exercise(first, second, url1, url2, output):
    """Use a fresh private pair as in network_shared.trial and finish with four completed runs."""
    one, two = Participant(first, url1, output), Participant(second, url2, output)
    try:
        private = [personal(one, True), personal(two, False)]
        require(not one.open(), "Expected an empty shared project")
        raw_a, accepted_id = recovery(one, 2, True)
        one.shot("recovery-unknown", 320)

        # The second real client sees the first calculation, not its recovery
        # controls, confirmation number or private measurement.
        two.open()
        require(one.owner != two.owner and one.profile["binding"] != two.profile["binding"] and
                one.profile["machine"] == two.profile["machine"], "Expected distinct participants on one machine")
        expect(two.find('#sharedRecovery')).to_be_hidden()
        expect(two.find('#sharedCommand')).to_be_empty()
        expect(two.find('#sharedStart')).to_be_enabled()
        a = dict(owner=one.owner, id=accepted_id, ns=2, parentRun='', parentOwner='', parentReceiptSha256='')
        two.observe(a, 'paused')
        require(lesson(two) == private[1], "Received another participant's exercise")

        raw_b, missing_id = recovery(two, 3, False)
        require(not missing_id, "Expected no initial delivery")
        independent = independent_server(one, raw_a)
        a, lost = reload_pending(one, raw_a, accepted_id)
        b, missing = reload_pending(two, raw_b, None)
        one.observe(a, 'paused')
        cmd, reply = one.response('projectResume', '#sharedRuns button[data-action=projectResume]:visible')
        require(cmd['id'] == reply['id'] == a['id'], 'Wrong resume target')
        one.observe(a, 'completed')
        one.observe(b, 'completed')
        two.response('projectRuns', '#sharedRefresh')
        two.observe(a, 'completed')
        c = one.start(3, parent=b)
        d = two.start(2, parent=a)
        runs = [a, b, c, d]
        require(len({r['id'] for r in runs}) == 4, "Expected distinct calculations")
        progress = []
        for person, expected in zip((one, two), private):
            _, listing = person.response('projectRuns', '#sharedRefresh')
            require(listing['total'] == len(listing['runs']) == 4, 'Duplicate after recovery')
            for run in runs:
                person.observe(run, 'completed')
            progress.append(check_personal(person, expected))
        one.check(['projectStart', 'projectResume', 'projectStart'])
        two.check(['projectStart', 'projectStart', 'projectStart'])
        require(two.writes()[0] == two.writes()[1] and
                len({r["command"] for r in one.writes() + two.writes()}) == 5, "Incorrect UUID reuse")
        return dict(status='passed', browser=one.browser, runs=runs, recovery=[lost, missing], personal=progress,
                    independent=independent,
                    commands=one.writes() + two.writes(), screenshots=one.shots + two.shots)
    finally:
        one.close()
        two.close()
