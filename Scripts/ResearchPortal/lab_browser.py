"""Verify the read-only lab panel against a live /api/instances snapshot."""
import math

from browser_instances import BrowserObserver
from dispatch_integration import require


PHASES = {"starting": "Запуск", "running": "Выполняется", "pausing": "Переход к паузе",
          "paused": "Пауза", "stopping": "Остановка", "completed": "Расчёт завершён",
          "cancelled": "Расчёт остановлен", "failed": "Ошибка расчёта"}


class LabBrowser:
    def __init__(self, stack, args, session):
        from playwright.sync_api import expect

        self.observer = BrowserObserver(stack, args.browser, args.out)
        self.page, self.expect = self.observer.page, expect
        self.base, self.overlay = session.url, None
        self.checked_loss = False
        self.page.route("**/*", self._route)
        self.page.goto(self.base + "#control")

    def _route(self, route):
        req = route.request
        if req.method == "GET" and req.url.startswith(self.base):
            if self.overlay is not None and req.url == self.base + "api/instances":
                return route.fulfill(status=200, json=dict(ok=True, instances=[self.overlay]))
            return route.continue_()
        self.observer.failures.append(f"Unexpected {req.method} {req.url}")
        return route.abort()

    def check(self):
        require(not self.observer.failures, str(self.observer.failures))

    def _verify(self, row):
        expect = self.expect
        key, pid, lab = row["id"], row["pid"], row["lab"]
        win, = [w for w in row["windows"] if w["scenario"] == "neuron-lab"]
        run = lab["run"]
        current = row["connection"] == "online" and not row["switching"]
        parent = self.page.locator(f'#instances > li[data-instance-id="{key}"][data-pid="{pid}"]')
        panel = parent.locator(".instanceLab")
        expect(panel).to_be_visible(timeout=12000)
        for field in ("active", "switching", "connection"):
            expect(parent).to_have_attribute("data-" + field, str(row[field]).lower(), timeout=12000)
        expect(parent.locator(".instanceProject")).to_have_attribute("data-open", str(row["project"]["open"]).lower())
        expect(parent.locator(".projectLabel")).to_have_text(
            (row["project"]["label"].strip() or "Без названия") if row["project"]["open"] else "Не открыт")
        attrs = {"parent-id": key, "parent-pid": pid, "view": lab["view"], "project": lab["project"],
                 "current": str(current).lower(), "visible": str(win["visible"]).lower(),
                 "minimized": str(win["minimized"]).lower(), "run-id": run["id"] if run else "",
                 "child-pid": run["pid"] if run else "", "phase": run["phase"] if run else "idle"}
        for field, value in attrs.items():
            expect(panel).to_have_attribute("data-" + field, value, timeout=12000)
        if current:
            expect(panel.locator(".labWarning")).to_be_hidden()
        else:
            expect(panel.locator(".labWarning")).to_contain_text("не подтверждено")
        visibility = {(True, False): "видно", (False, False): "скрыто", (True, True): "свёрнуто",
                      (False, True): "скрыто и свёрнуто"}
        expect(panel.locator(".labWindow")).to_have_text("Окно " + visibility[win["visible"], win["minimized"]])
        project = {"catalog": "Каталог проектов", "record": "Просмотр записи",
                   "project": "Отдельный проект" + (" · " + lab["label"] if lab["label"] else "")}
        expect(panel.locator(".labProject")).to_have_text(project[lab["view"]])
        expect(panel.locator(".labOpening")).to_have_text(lab["project"])
        expect(panel.locator(".labRun")).to_have_text(attrs["run-id"])
        expect(panel.locator("button, input, a")).to_have_count(0)
        owner = "Родительский процесс · PID " + pid
        if run and run["pid"]:
            owner += " · Дочерняя консоль · PID " + run["pid"]
            expect(self.page.locator(f'#instances > li[data-pid="{run["pid"]}"]')).to_have_count(0)
        expect(panel.locator(".labOwner")).to_have_text(owner)
        if not run:
            expect(panel.locator(".labMetrics")).to_be_hidden()
            return parent
        expect(panel.locator(".labPhase")).to_have_text(PHASES[run["phase"]])
        expect(panel.locator(".labMetrics")).to_be_visible()
        expect(panel.locator(".labTicks")).to_have_text(str(run["ticks"]))
        expect(panel.locator(".labHz")).to_have_text(f'{run["hz"]} Гц')
        value, unit = panel.locator(".labTime").inner_text().split()
        require(unit == "мс" and math.isclose(float(value.replace(",", ".")), run["ticks"] * 1000 / run["hz"],
                                              rel_tol=1e-14, abs_tol=5.1e-10), "Wrong model time")
        if run["points"]:
            expect(panel.locator(".labPoint")).to_have_text(f'{run["point"]} из {run["points"]}')
            expect(panel.locator(".labClock")).to_have_text("Модельное время точки")
        else:
            expect(panel.locator(".labSeries")).to_be_hidden()
        return parent

    def _loss(self, row):
        # Replay an observed, stable pause in the browser only. The GUI and
        # the dispatcher remain live and receive no commands from this test.
        self.overlay = dict(row, switching=True)
        self.page.reload()
        self._verify(self.overlay)
        self.overlay = dict(row, connection="disconnected")
        self.page.reload()
        self._verify(self.overlay)
        # Never publish a child PID matching its parent, even for one poll.
        lab = row["lab"]
        self.overlay = dict(row, lab=dict(lab, run=dict(lab["run"], pid=row["pid"])))
        self.expect(self.page.locator("#instancePanel")).to_have_attribute("data-state", "offline", timeout=12000)
        self._verify(dict(row, connection="disconnected"))
        self.overlay = None
        self.page.reload()
        self._verify(row)
        self.checked_loss = True

    def observe(self, row):
        parent = self._verify(row)
        run = row["lab"]["run"]
        if run and run["phase"] == "paused" and not self.checked_loss:
            self._loss(row)
        self.observer.visits += 1
        for width in (320, 390, 1360):
            self.page.set_viewport_size({"width": width, "height": 850})
            require(self.page.evaluate("document.documentElement.scrollWidth <= innerWidth"),
                    f"Lab panel overflow at {width}")
            if self.observer.out and width != 320:
                name = f"lab-{self.observer.visits:02}-{width}.png"
                parent.screenshot(path=str(self.observer.out / name))
        self.check()
