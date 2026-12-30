"""Verify RDK project document transactions in a private offscreen Fig5 window."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path

from desktop_integration import DesktopTemp, fig5, launch
from dispatch_integration import require, sha
from live_designer import step
from save_designer import ATTACHMENT, documents, snapshot


def exercise(base, driver):
    home = base / "desktop-01"
    steps, source = home / "steps", home / "Fig5"
    a, b = source / "training-01.v1.json", source / "trace_02.json"
    first, opaque, other = b'{"n":1}\n', b"x\x00y\r\n", b'{"n":9}\n'

    def unchanged(signal, acknowledgement):
        before = snapshot(source)
        step(steps, driver, signal, acknowledgement)
        require(snapshot(source) == before, f"Project changed at {signal}")

    (steps / "documents.flag").touch(exist_ok=False)
    step(steps, driver, "01-input", "01-plain")
    documents(source, 1, 1)
    require(a.read_bytes() == other and not b.exists(), "Ordinary save changed unregistered documents")
    unchanged("02-register", "02-registered")
    b.write_bytes(other)
    unchanged("03-appeared", "03-refused")
    copy = home / "copy"
    documents(copy, 0.5, 2)
    require((copy / a.name).read_bytes() == (copy / b.name).read_bytes() == other,
            "The independent copy did not preserve attachments from disk")
    exported = snapshot(copy)
    b.unlink()
    step(steps, driver, "04-restore", "04-saved")
    documents(source, 0.5, 2)
    require(a.read_bytes() == first and b.read_bytes() == opaque, "Joint commit changed payload bytes")
    step(steps, driver, "05-ordinary", "05-saved")
    documents(source, 0.5, 3)
    require(a.read_bytes() == first and b.read_bytes() == opaque, "Ordinary save rewrote the payload")

    # A same-size edit with the old timestamp must still invalidate the baseline.
    stamp = a.stat()
    a.write_bytes(other)
    os.utime(a, ns=(stamp.st_atime_ns, stamp.st_mtime_ns))
    require((a.stat().st_size, a.stat().st_mtime_ns) == (stamp.st_size, stamp.st_mtime_ns),
            "Could not reproduce the original size and timestamp")
    unchanged("06-replaced", "06-refused")
    a.write_bytes(first)
    step(steps, driver, "07-restore", "07-saved")
    documents(source, 0.5, 3)
    require(a.read_bytes() == first and b.read_bytes() == opaque, "Configuration save changed documents")
    b.unlink()
    unchanged("08-removed", "08-refused")
    b.write_bytes(opaque)
    step(steps, driver, "09-restore", "09-saved")
    documents(source, 0.75, 4)
    require(a.read_bytes() == b'{"n":2}\n' and b.read_bytes() == b"", "Retry lost the empty document")
    a.write_bytes(other)
    step(steps, driver, "10-reopen", "10-verified")
    documents(source, 0.75, 5)
    require(a.read_bytes() == other and b.read_bytes() == b"" and snapshot(copy) == exported,
            "Reopening overwrote unrelated data or changed the copy")
    log = (steps / "live.txt").read_text(encoding="utf-8").splitlines()
    require(log[-1:] == ["OK PASS"] and all(line.startswith("OK ") for line in log), "Incomplete Qt checks")
    return log


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--driver", type=Path, required=True)
    parser.add_argument("--project", type=Path, required=True)
    args = parser.parse_args()
    driver = args.driver.resolve(strict=True)
    files = fig5(args.project)
    with DesktopTemp(prefix="nm-docs-") as root, ExitStack() as stack:
        base = Path(root).resolve()
        instances = base / "instances"
        for directory in (instances, base / "ipc"):
            directory.mkdir(mode=0o700)
        known = {}
        inputs = {**files, "attachment.bin": ATTACHMENT, "training-01.v1.json": b'{"n":9}\n'}
        key = launch(stack, driver, instances, inputs, known, live=True)
        native = exercise(base, known[key][0])
    require(fig5(args.project) == files, "Original project changed")
    print(json.dumps(dict(status="passed", driver_sha256=sha(driver), native=native), indent=2))


if __name__ == "__main__":
    main()
