"""Verify the course's browser evidence against real Fig5 workers in a private local queue."""
import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import shutil
from tempfile import TemporaryDirectory
from types import SimpleNamespace

from playwright.sync_api import expect

from background_designer import check_snapshot, measure, request, source
from browser_fig5_practice import Practice, readings
from designer_integration import Designer, project_files, verify_state
from desktop_integration import DesktopTemp, environment, fig5, launch
from dispatch_integration import Session, read, require, session, sha, submit
from fig5_pairs import EXPERIMENT
from fig5_signals import ROW, read_archive
from live_designer import step
from native_browser import NativeBrowser
import native_queue
from queue_replay import frozen, replay
from schedule_delivery import paused
from worker_interactive import FILES, compact, same, sha as digest


STORAGE = "NeuroModeler.course.v1"
SKILL = '#coursePractice [data-skill="browser"]'


class Course(Practice):
    def __init__(self, stack, args, test, topic):
        self.topic, self.events, self.window = topic, [], None
        self.out = args.out / topic
        NativeBrowser.__init__(self, stack, SimpleNamespace(browser=args.browser, out=self.out), test)
        self.chapter("pending")
        self.control()
        expect(self.page.locator("#runs > li")).to_have_count(0)
        self.queue = test.api()["queue"]
        files = [dict(path=n, bytes=(test.project / n).stat().st_size, sha256=sha(test.project / n)) for n in FILES]
        self.initial = dict(experiment=EXPERIMENT, publication="neuron:publication:2022", engineSha256=sha(test.console),
                            snapshotSha256=digest(compact(dict(version=1, files=files))))
        self.reference = list(ROW.iter_unpack(read_archive(test.portal.parent / "data/Fig5.dat")))
        self.private = test.home.parent
        (self.private / "http").mkdir()

    def chapter(self, status):
        self.page.goto(self.session.url + "#course/" + self.topic)
        skill = self.page.locator(SKILL)
        expect(skill).to_be_visible()
        expect(skill).to_have_attribute("data-status", status)
        desktop = int(bool(self.window))
        if self.topic == "08":
            entry = self.page.locator('#coursePractice [data-skill="desktop"]')
            expect(entry).to_have_attribute("data-status", "verified" if desktop else "pending")
            expect(entry.locator(".cr-proof li")).to_have_count(desktop)
        expect(self.page.locator("#coursePractice [data-status=verified]")).to_have_count(desktop + int(status == "verified"))
        if status == "pending":
            same("no premature browser evidence", [self.window["proof"]] if desktop else [], self.evidence())
        else:
            expect(skill.locator(".cr-proof li")).to_have_count(1)

    def control(self):
        self.page.locator('#courseBody a[href="#control"]').click()
        expect(self.page.locator("#connection")).to_have_attribute("data-state", "online", timeout=15000)

    def evidence(self):
        return self.page.evaluate("k => JSON.parse(localStorage.getItem(k))?.evidence ?? []", STORAGE)

    def _click(self, button, expected):
        body, reply = super()._click(button, expected)
        if body["action"] != "edit":
            same("queue on browser POST", self.queue, body["queue"])
            self.events.append(dict(id=reply["id"], request=body))
        return body, reply

    def open_result(self, key):
        row = self._row(key)
        expect(row).to_have_attribute("data-state", "completed", timeout=30000)
        with self.page.expect_response(self.session.url + f"api/runs/{key}/result") as response:
            row.locator('[data-action="result"]').click()
        require(response.value.status == 200 and
                response.value.json() == self.session.api(suffix=f"/{key}/result"), "Unexpected result")
        panel = self.page.locator("#runResult")
        expect(panel).to_be_visible()
        expect(panel).to_have_attribute("data-run-id", key)
        expect(panel).to_have_attribute("data-receipt", sha(self.session.run_dir(key) / "receipt.json"))
        return panel

    def paused_replay(self, original):
        row = self._row(original["id"])
        row.locator('[data-action="replay"]').click()
        expect(row.locator("#queueReplayReceipt")).to_have_text(original["receiptSha256"])
        row.locator("#queueReplayPaused").check()
        _, reply = self._click(row.locator("#queueReplayCommit"), replay(self.queue, original, paused=True))
        key = reply["id"]
        paused(self.session, key, 1)
        expect(self._row(key)).to_have_attribute("data-state", "paused", timeout=15000)
        self.resume(key)
        return key

    def proof(self, skill, action, receipts, commands):
        run_key = digest(compact(["course-evidence/1", self.queue, receipts]))
        proof_key = digest(compact(["course-practice/1", self.topic, action, run_key, commands]))
        self.page.wait_for_function(
            "([k,s]) => JSON.parse(localStorage.getItem(k))?.evidence?.some(row => row.skill === s)",
            arg=[STORAGE, skill])
        mark, = [row for row in self.evidence() if row["skill"] == skill]
        at = mark["completedAt"]
        require(type(at) is int and at > 0, "Invalid course evidence time")
        same("practice record", dict(topic=self.topic, skill=skill, action=action,
             interface="window" if skill == "desktop" else "browser",
             runKey=run_key, proofKey=proof_key, completedAt=at), mark)
        return mark

    def window_proof(self, key):
        events = read(self.session.home / "queue.json")["commands"]
        token, = [uid for uid, event in events.items() if event["id"] == key and
                  event["request"]["action"] == "resume" and event.get("initiatedBy") == "window"]
        hashed = digest(token.encode("utf-8"))
        result = self.session.api(suffix=f"/{key}/result")
        same("digest of one native resume", hashed, result["windowResume"])
        require(token not in json.dumps(result), "Raw resume command exposed in result")
        receipt = sha(self.session.run_dir(key) / "receipt.json")
        mark = self.proof("desktop", "resume", [[key, receipt]], [[self.events[0]["request"]["command"], "", hashed]])
        self.window = dict(proof=mark, windowResume=hashed)
        self.chapter("pending")
        self.page.locator("#coursePractice").screenshot(path=str(self.out / "desktop-only.png"))
        self.control()

    def confirm(self, keys, last):
        # Reconstruct the two domain-separated digests from the accepted POSTs,
        # the dispatcher's journal and the files, never from JS or the stored mark.
        run_ids, commands = [], []
        journal = read(self.session.home / "queue.json")["commands"]
        require(set(keys) == {event["id"] for event in self.events}, "Wrong browser targets")
        for key in keys:
            receipt = sha(self.session.run_dir(key) / "receipt.json")
            same("persisted receipt", self.session.find(key)["receiptSha256"], receipt)
            run_ids.append([key, receipt])
            operations = {}
            for event in self.events:
                if event["id"] != key:
                    continue
                request = dict(event["request"])
                same("queue identity", self.queue, request.pop("queue"))
                token = request["command"]
                recorded = journal[token]
                require(recorded["id"] == key and recorded["request"] == request and
                        recorded.get("initiatedBy", "browser") == "browser", "Unbound browser action")
                op = request["action"]
                require(op not in operations, "Duplicate browser operation")
                operations[op] = token
            commands.append([operations.get("submit") or operations.get("replay", ""),
                             operations.get("stimulate", ""), operations.get("resume", "")])
        action = {"08": "submit", "09": "replay"}[self.topic]
        mark = self.proof("browser", action, run_ids, commands)
        marks = [mark] + ([self.window["proof"]] if self.window else [])
        same("all proof records", marks, self.evidence())
        window = self.window
        self.open_result(last)
        self.chapter("verified")
        self.page.locator("#coursePractice").screenshot(path=str(self.out / "verified.png"))
        same("one record despite reopening", marks, self.evidence())
        self.page.reload()
        self.chapter("verified")
        same("restored evidence", marks, self.evidence())
        self.page.locator('#courseBody aside a[href="#course"]').click()
        self.page.locator("#courseReset").click()
        self.page.locator("#courseForget").click()
        self.window = None
        self.chapter("pending")
        self.control()
        for key in keys:
            self.open_result(key)
        self.chapter("pending")
        self.check()
        same("runs intact after clearing", run_ids,
             [[k, sha(self.session.run_dir(k) / "receipt.json")] for k in keys])
        same("no further commands", journal, read(self.session.home / "queue.json")["commands"])
        same("unchanged Fig5", self.session.before, {p.name: sha(p) for p in self.session.project.iterdir()})
        for key, receipt in run_ids:
            src, dst = self.session.run_dir(key), self.out / key
            (dst / "output").mkdir(parents=True)
            for name in ("request.json", "receipt.json", "inputs.json", "output/manifest.json", "output/trace.bin",
                         "output/schedule.json", "binding.json", "approval.json"):
                if (src / name).is_file():
                    shutil.copyfile(src / name, dst / name)
                    same("export " + name, sha(src / name), sha(dst / name))
            same("exported receipt", receipt, sha(dst / "receipt.json"))
        return dict(proof=mark, desktop=window, queue=self.queue, receipts=run_ids, browserActions=self.events,
                    checked=["pending-before-last-open", "hashes", "deduplication", "reload", "clear", "read-only"])


def interactive(args):
    with session(args) as s, ExitStack() as stack:
        b = Course(stack, args, s, "09")
        b.page.locator("#startInteractive").uncheck()
        b.page.locator("#startPaused").uncheck()
        _, reply = b._click(b.page.locator("#submitRun"), submit())
        control = reply["id"]
        s.wait(control, "completed")
        fixed = s.verify(control)
        require("windowResume" not in s.api(suffix=f"/{control}/result"), "Unexpected native resume for control")
        panel = b.open_result(control)
        expect(panel.locator("#runMatch")).to_have_attribute("data-match", "true")
        panel.screenshot(path=str(b.out / "control.png"))
        keys, cases = [control], {}
        for name, tick in (("D", 2400), ("E", 2401)):
            key = b.submit(tick)
            primary = b.show(name, key)
            before = frozen(s.run_dir(key))
            first = readings(b.page, name, primary, tick, False, b.out)
            first["firstTickVsArchive"] = next((i for i, (row, archived) in
                enumerate(zip(primary["rows"], b.reference, strict=True))
                if any(abs(x - y) > (0 if c in (3, 6, 8) else 1e-12)
                       for c, (x, y) in enumerate(zip(row, archived, strict=True)))), None)
            same("first difference vs archive", 2400 if name == "D" else None, first["firstTickVsArchive"])
            again = (b.paused_replay if name == "D" else b.repeat)(primary["row"])
            s.wait(again, "completed")
            same("missing an opened replay", [], b.evidence())
            if name == "E":
                b.chapter("pending")
                b.control()
            repeated = b.show(name, again, primary)
            second = readings(b.page, name, repeated, tick, True, b.out)
            cases[name] = dict(primary=first, replay=second)
            same("replay left original intact", before, frozen(s.run_dir(key)))
            keys.extend([key, again])
        require(len(set(keys)) == len(s.api()["runs"]) == 5 and
                len(b.events) == len(read(s.home / "queue.json")["commands"]) == 10, "Wrong number of runs/actions")
        return dict(control=fixed, cases=cases, **b.confirm(keys, keys[-1]))


def desktop(args, files):
    require(not args.driver.samefile(args.gui), "Separate Qt driver and GUI required")
    with DesktopTemp(prefix="nm-course-") as root, ExitStack() as stack:
        base = Path(root).resolve()
        instances = base / "instances"
        for folder in (instances, base / "ipc"):
            folder.mkdir(mode=0o700)
        s = Session(base, args.portal, args.dispatcher, args.console, args.project)
        s.env = environment(base, instances)
        stack.callback(s.close)
        s.start_manager()
        s.start_web()
        b = Course(stack, args, s, "08")
        known = {}
        # A second, untouched same-name project rules out selecting the wrong desktop.
        other = launch(stack, args.gui, instances, files, known, language="ru")
        current = launch(stack, args.driver, instances, files, known, live=True, language="ru")
        api = Designer(s, known)
        api.online()
        original, neighbour = api.inspect(current), api.inspect(other)
        for state in (original, neighbour):
            verify_state(state, 1, False)
        before = project_files(base, files)
        driver = known[current][0]
        steps = base / "desktop-02" / "steps"
        for name in ("russian.flag", "course08.flag"):
            (steps / name).touch(exist_ok=False)

        # First direction: the browser submits and the QTest driver selects that row.
        b.page.locator("#startInteractive").uncheck()
        first = b.submit_paused()
        native_queue.paused(s, first)
        (steps / "01.id").write_text(first, encoding="ascii")
        step(steps, driver, "queue.flag", "01-resumed")
        s.wait(first, "completed")
        fixed = s.verify(first)
        panel = b.open_result(first)
        expect(panel.locator("#runMatch")).to_have_attribute("data-match", "true")
        panel.screenshot(path=str(b.out / "control.png"))
        b.window_proof(first)

        # Reverse direction: the same Qt window prepares a fresh snapshot at amplitude 1.
        step(steps, driver, "02-submit", "03-paused")
        prepared, accepted = (read(steps / (name + ".json")) for name in ("02", "03"))
        require(prepared["revision"] == original["revision"] and prepared["amplitude"] == 1
                and prepared["commandState"] == "confirm" and accepted["commandState"] == "accepted",
                "Snapshot confirmation did not match the live channel")
        second = accepted["acceptedId"]
        row = native_queue.paused(s, second)
        message = dict(request(original), command=row["source"]["command"])
        expected = source(message, False)
        binding = check_snapshot(s, second, expected)
        b.observe(second, expected)
        b.resume(second)
        result = measure(s, second, expected)
        require("windowResume" not in s.api(suffix=f"/{second}/result"), "Native origin is not native resume")
        step(steps, driver, "04-finished", "04-verified")
        require((steps / "live.txt").read_text(encoding="utf-8").splitlines()[-1:] == ["OK PASS"],
                "Qt did not verify both final states")
        same("two amplitudes of 1", fixed["sha256"], result["sha256"])
        same("stable snapshot", binding, check_snapshot(s, second, expected))
        native_queue.history(s, [(first, "submit", "browser"), (first, "resume", "window"),
                                 (second, "submit", "window"), (second, "resume", "browser")])
        b.chapter("pending")
        b.control()
        b.observe(second, expected, "completed")
        panel = b.open_result(second)
        b._origin(panel, expected, "#runSource")
        expect(panel.locator("#runMatch")).to_have_attribute("data-match", "true")
        panel.screenshot(path=str(b.out / "snapshot.png"))
        for name in ("01", "02", "03", "04"):
            for ext in (".png", ".json"):
                shutil.copyfile(steps / (name + ext), b.out / ("qt-" + name + ext))
        shutil.copyfile(steps / "live.txt", b.out / "live.txt")
        proof = b.confirm([first, second], second)
        same("source unchanged", original, api.inspect(current))
        same("neighbour unchanged", neighbour, api.inspect(other))
        same("no implicit save", before, project_files(base, files))
        require(len(s.api()["runs"]) == 2, "Unexpected queue submissions")
        return dict(control=fixed, native=result, **proof)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("portal", "dispatcher", "console", "project", "gui", "driver"):
        parser.add_argument("--" + name, type=Path, required=name not in ("gui", "driver"))
    parser.add_argument("--topic", choices=("08", "09"))
    parser.add_argument("--out", type=Path)
    parser.add_argument("--browser", choices=("chromium", "firefox"), required=True)
    args = parser.parse_args()
    require(bool(args.gui) == bool(args.driver), "--gui and --driver must occur together")
    if not args.out:
        with TemporaryDirectory() as temp:
            args.out = Path(temp) / "report"
            run(args)
    else:
        run(args)


def run(args):
    for name, value in vars(args).items():
        if isinstance(value, Path):
            setattr(args, name, value.resolve(strict=name != "out"))
    require(args.project not in args.out.parents, "Choose an output directory outside Fig5")
    require(args.topic != "08" or args.driver, "Topic 08 requires --driver and --gui")
    files = fig5(args.project)
    args.out.mkdir(parents=True, exist_ok=False)
    report = {"browser": args.browser}
    if args.topic != "08":
        report["09"] = interactive(args)
    if args.driver and args.topic != "09":
        report["08"] = desktop(args, files)
    same("source files", files, fig5(args.project))
    report["status"] = "passed"
    report["binaries"] = {name: sha(path) for name, path in vars(args).items()
                          if isinstance(path, Path) and path.is_file()}
    text = json.dumps(report, indent=2, allow_nan=False)
    (args.out / "course-actions.json").write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
