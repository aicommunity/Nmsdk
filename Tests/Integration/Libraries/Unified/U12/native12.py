"""Replay selected U10 and U11 cell graphs on M40 with one common queue."""
import json
import sys
from pathlib import Path

import combined
import coupled
from cases10 import classes
from design12 import readcases
from fullcheck import sensors
from inspect10 import Audit
from markers import packet
from output import launch, valid
from study10 import read
from wiring import state


def signature(r, spikes, count, modes):
    """Keep classes, both directions of clock failure, and missing launches distinct."""
    shifts = []
    for end in r["ends"]:
        delta = next((tick-end-22 for tick, _ in spikes if end <= tick <= end+80), None)
        shifts.append(None if delta is None else int(delta > 2)-int(delta < -2))
    rec = r["rec"] if "rec" in r else r["recognition"]
    errors = tuple(bool(rec.get(k, 0)) for k in ("absent", "wrong", "multiple", "conflict", "outside"))
    outcomes = []
    for method in modes:
        results = tuple(method[k]["score"]["ok"] for k in ("actual", "timed", "ideal", "first", "wait")
                        if k in method)
        live = method["actual"]["score"]
        flags = tuple(bool(live.get(k, 0)) for k in ("invalid", "miss", "extra", "early", "tail", "wrong_line"))
        outcomes.append((results, live.get("relative_ok"), flags))
    return r["part"], tuple(r["truth"]), count, len(spikes), errors, tuple(shifts), tuple(outcomes)


def check_result(want, got, saved):
    assert got == saved["got"]
    # Silence and invalid inputs have sparse counters in the original records.
    for key, n in coupled.grade(want, got).items():
        assert saved["score"].get(key, 0) == n


def check_latch(starts, messages, aa, mode):
    """Check address retention independently of the event loop in combined.switches."""
    expected = []
    # route breaks ties by signed direction, switches by output channel.
    for tick, channel in sorted(starts):
        past = [(at, i) for at, i in messages if at <= tick]
        if mode == "wait":
            begin = max((a for a in aa if a <= tick), default=-1)
            past = [(at, i) for at, i in past if at >= begin]
            if not past:
                stop = min((a for a in aa if a > tick), default=float("inf"))
                past = [(at, i) for at, i in messages if tick < at < stop][:1]
        if past:
            at, slot = past[0 if mode == "first" else -1]
            expected.append((max(tick, at), channel, slot))
    assert combined.switches(starts, messages, aa, mode) == expected


def variable(audit, d, r, live, aa, bb, other):
    pulses = combined.sense(aa, bb)
    assert [list(p) for p in pulses] == r["signals"]
    sensors(audit, aa, bb, pulses)
    donor = None
    if other is not None:
        donor = packet(aa[0], aa[0]+other)
        sensors(audit, aa, [aa[0]+other], donor)
    for policy in ("latest", "first", "wait"):
        check_latch(live, pulses, aa, policy)
    for key, entry in r["answers"].items():
        net = d["models"][key]["net"]
        for name, saved in entry["modes"].items():
            if name in ("memory", "reset"):
                y = state(net, live, aa[0], bb[0], name == "reset", audit.add)
            else:
                starts = r["starts"].get(name, live)
                policy = name if name in ("first", "wait") else "latest"
                y = combined.trigger(net, starts, donor if name == "swapped" else pulses,
                                     aa, policy, audit.add)
            check_result(entry["target"], y, saved)


def verify(action, g):
    assert g in ("part02", "part03") and action in ("prepare", "verify")
    audit = Audit()
    seen, selected = set(), []
    for t in readcases(g):
        for kind, inputs in (("c", coupled.inputs), ("v", combined.tests)):
            d = read(g+kind, t["i"])
            bank = d["steps"][-1]["network"]["upper"]
            for index, (args, r) in enumerate(zip(inputs(t), d["rows"], strict=True)):
                part, x, truth, ends, *extra = args
                assert (part, truth, ends) == (r["part"], r["truth"], r["ends"])
                if (len(ends) == 2) != (g == "part03"):
                    continue
                if kind == "c":
                    obs = r["detectors"]
                    modes = [r["responses"][key] for key in ("parallel", "record")]
                    count = None
                else:
                    ds, aa, bb, other = extra
                    assert extra == [r[k] for k in ("ds", "aa", "bb", "other")]
                    obs = r["observed"]
                    modes = [r["answers"][key]["modes"] for key in ("1", "2")]
                    count = len(r["signals"])
                spikes = coupled.route(bank, obs)
                tag = (kind, signature(r, spikes, count, modes))
                if t["i"] > 2 and tag in seen:
                    continue
                seen.add(tag)
                selected.append((t["i"], index, tag))
                for m, ts in zip(bank, obs, strict=True):
                    audit.add(m, x, ts)
                rec, starts, ideal, timed = coupled.classify(spikes, truth, ends)
                assert rec == r.get("rec", r.get("recognition"))
                if kind == "c":
                    assert starts == r["starts"] and coupled.target(classes(t), ideal) == r["want"]
                    for method in ("parallel", "record"):
                        net = d["generators"][method]["net"]
                        for name, times in starts.items():
                            y = launch(net, times, audit.add)
                            assert (y is None) == (not all(map(valid, times)))
                            check_result(r["want"], y, r["responses"][method][name])
                else:
                    for name, ticks in (("actual", spikes), ("ideal", ideal), ("timed", timed)):
                        assert r["starts"][name] == [list(p) for p in combined.signed(ticks)]
                    for key, entry in r["answers"].items():
                        assert entry["target"] == combined.target(t, int(key), combined.signed(ideal), ds)
                    variable(audit, d, r, combined.signed(spikes), aa, bb, other)
    path = Path("logs", "native-"+g+".json")
    manifest = json.dumps(selected, separators=(",", ":"))+"\n"
    if action == "prepare":
        with path.open("x") as f:
            f.write(manifest)
    else:
        assert path.read_text() == manifest
    print("selected", len(selected), "signatures", len(seen), "calls", len(audit.requests), file=sys.stderr)
    audit.close(action, g)


if __name__ == "__main__":
    verify(*sys.argv[1:])
