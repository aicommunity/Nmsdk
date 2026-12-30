"""Check a temporarily unreadable Windows control record without advancing the model."""
import json
import time

from dispatch_integration import arguments, command, read, require, session, until
from schedule_delivery import accepted, counters, interactive, paused, stimulate


def exercise(s, transient):
    import msvcrt

    key = accepted(s, interactive())
    paused(s, key, 0)
    folder = s.run_dir(key)
    marker = (folder / "started").read_bytes()
    receipt = folder / "receipt.json"
    # Deny the worker a single byte in this test's private job. Never alter
    # the file itself or attempt to resume from an unreadable command.
    with (folder / "control.json").open("r+b") as f:
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        try:
            if transient:
                time.sleep(.095)
            else:
                until(receipt.is_file, 10)
        finally:
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
    if transient:
        # A fresh worker acknowledgement proves we did not read an old pause.
        accepted(s, stimulate(key, 800, .25), key)
        paused(s, key, 1)
        accepted(s, command("cancel", id=key), key)
        outcome, diagnostic, counts = "cancelled", "", (1, 1, 0)
    else:
        outcome, diagnostic, counts = "failed", "Missing or invalid control record", (0, 0, 0)
    row = s.wait(key, outcome)
    result = read(receipt)["result"]
    require(result["outcome"] == outcome and result.get("diagnostic", "") == diagnostic
            and row["ticks"] == 0 and counters(row) == counts and (folder / "started").read_bytes() == marker,
            f"Unexpected response to locked control: {row}")
    s.api(suffix=f"/{key}/result", status=409)
    return dict(outcome=outcome, diagnostic=diagnostic, counters=counts, ticks=row["ticks"])


if __name__ == "__main__":
    with session(arguments()) as test:
        print(json.dumps(dict(transient=exercise(test, True), persistent=exercise(test, False), status="passed")))
