"""Verify independent browser, cancellation and interrupted publication evidence."""
from copy import deepcopy
import re
import unittest
from uuid import UUID

from iris_pilot import canonical
import iris_protocol as iris
from iris_protocol import fields, require
from test_iris_sources_lesson import DOC
import test_iris_practice_lesson as practice


def check_run(run, key, engine, state):
    require(run == dict(actor="browser", id=key, engineSha256=engine, partial=0, profileSha256=iris.PROFILE_SHA,
                        state=state, stages=[], receiptSha256=None), "Unexpected solver result")


def validate(proof):
    delivery = proof["delivery"]
    require(set(delivery) == {"W15", "local", "L11", "L12"}, "Missing host")
    require(set(proof["linuxBrowser"]) == {"L11", "L12"}, "Missing Linux browser run")
    base = iris.read_json(DOC/"IrisPracticeEvidence.json", "prior coverage")
    for host in ("local", "L11", "L12"):
        # Apply the same domain checks to each capture, binding the browser
        # and the cancellation probe to binaries from that one installation.
        view = deepcopy(base)
        view["dispatch"].update(delivery)
        if host == "local":
            for browser in ("chromium", "firefox"):
                view["browser"][browser]["delivery"] = proof["workstationBrowser"][browser]
        else:
            view["browser"] = proof["linuxBrowser"][host]
            view["dispatch"]["local"], view["dispatch"][host] = delivery[host], delivery["local"]
        practice.validate(view)

    simulation = proof["simulatedRecovery"]
    fields(simulation, "recovery", starts=0, rejected=12, synthetic=True, status="passed",
           **{k: delivery["local"]["smoke"][k] for k in ("dispatcher", "portal")})
    require([r["interruption"] for r in simulation["recovered"]] == ["beforeMove", "afterMove", "afterFailure"]
            and all(r["state"] == "failed" for r in simulation["recovered"]), "Partial simulated recovery")
    require(len({r["id"] for r in simulation["recovered"]}) == 3, "Duplicate simulated run")

    regular = delivery["L11"]["smoke"]
    slow = proof["instrumented"]
    require(set(slow) == {"delayed", "interrupted", "before", "after"}, "Incomplete restart suite")
    require(len({s["dispatcher"] for s in slow.values()}) == 1, "Instrumented binaries differ")
    require(proof["instrumentation"]["productionSha256"] != proof["instrumentation"]["testSha256"],
            "Instrumented source not distinguished")
    text = (DOC/"IrisStorage.md").read_text(encoding="utf-8")
    measured = [line.split("|")[2:5] for line in text.splitlines()
                if line.startswith(("| Задержка записи ", "| Повтор после прерывания "))]
    table = [[float(v.replace(" ", "").replace(",", ".")) for v in cells] for cells in measured]
    require(table == [[slow[key]["result"]["elapsedMs"], len(slow[key]["reads"]),
                       max(r["latencyMs"] for r in slow[key]["reads"])] for key in ("delayed", "interrupted")],
            "Timing table differs from the observations")
    seen = set()
    for name, row in slow.items():
        fields(row, name, status="passed", solverExited=True, engine=regular["engine"], portal=regular["portal"])
        require(row["dispatcher"] != regular["dispatcher"], "Instrumentation attributed to the production build")
        command = row["command"]
        job, queue = command["command"], command["queue"]
        require(job == str(UUID(job)) and job not in seen and re.fullmatch("[0-9a-f]{64}", queue), "Job identity")
        seen.add(job)
        fields(command, name, action="irisStart", after="")
        ack = dict(id=job, ok=True, queue=queue)
        if name != "delayed":
            fields(row["aborted" if name == "interrupted" else "interrupted"], name, status=503,
                   reply=dict(ok=False, error="outcome_unknown"))
        if name in ("before", "after"):
            fields(row, name, phase=name, testPauseMs=10000, workerStartedForFirst=False, duplicate=ack)
            check_run(row["firstState"], job, regular["engine"], "failed")
            request = row["firstRequest"]
            fields(request, name, command=command, actor="browser", seconds=1462, engineSha256=regular["engine"],
                   profileSha256=iris.PROFILE_SHA, inputs=regular["source"])
            fields(row["pending"], name, id=job, requestSha256=iris.digest(canonical(request)))
            require(re.fullmatch(r"\.iris-prepare-[a-zA-Z0-9]{6}", row["pending"]["preparing"]), "Staging name")
            fields(row["nextCommand"], name, action="irisStart", after=job, queue=queue)
            job = row["nextCommand"]["command"]
            require(job == str(UUID(job)) and job not in seen, "Unexpected automatic retry")
            seen.add(job)
        else:
            fields(row, name, restart=name == "interrupted", testDelayMsPerFile=1000, files=6)
            fields(row["result"], name, status=200, reply=ack)
            require(6000 <= row["result"]["elapsedMs"] < 25000, "Invalid delay measurement")
            reads = row["reads"]
            require(len(reads) == 22 and {r["files"] for r in reads} == set(range(6)), "No concurrent reads")
            require(all(0 <= r["latencyMs"] < 2500 and r["atMs"] < row["result"]["elapsedMs"] for r in reads),
                    "Queue unresponsive during copy")
        check_run(row["final"], job, regular["engine"], "cancelled")


class IrisStorage(unittest.TestCase):
    def setUp(self):
        self.proof = iris.read_json(DOC/"IrisStorageEvidence.json", "storage tests")

    def test_delivery(self):
        validate(self.proof)

    def test_false_completion_missed_duplicate_or_blocked_read(self):
        for mutation in (lambda s: s["before"].update(workerStartedForFirst=True),
                         lambda s: s["after"]["firstState"].update(state="completed"),
                         lambda s: s["delayed"]["reads"][-1].update(latencyMs=5000),
                         lambda s: s["interrupted"]["result"]["reply"].update(id=s["after"]["final"]["id"]),
                         lambda s: s["before"]["firstRequest"].update(seconds=1461)):
            case = deepcopy(self.proof)
            mutation(case["instrumented"])
            with self.assertRaises(ValueError):
                validate(case)


if __name__ == "__main__":
    unittest.main()
