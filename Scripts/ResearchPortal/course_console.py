"""Verify the optional course receipts from the direct Fig5 console, never from service modes."""
import argparse
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import subprocess

from console_help import output
from desktop_integration import DesktopTemp, fig5
from dispatch_integration import require, sha
from fig5_signals import ROW, read_archive
from smoke import check_signal
import worker_interactive as worker


ENV = "NMSDK_COURSE_REQUEST"
RUN = ("--start-calc", "--calc-time", "0.4", "--exit-after-calc")


class Trial:
    def __init__(self, base, args):
        self.base = base
        self.files = fig5(args.project)
        self.exe = base / args.console.name
        shutil.copy2(args.console, self.exe)
        self.env = {k: v for k, v in os.environ.items() if k.upper() in {
            "PATH", "SYSTEMROOT", "WINDIR", "SYSTEMDRIVE", "COMSPEC", "PATHEXT", "LANG", "LC_ALL",
            "LD_LIBRARY_PATH", "DYLD_LIBRARY_PATH"}}
        for var in ("PATH", "LD_LIBRARY_PATH"):
            self.env[var] = os.pathsep.join(filter(None, (str(args.console.parent), self.env.get(var))))
        self.env.update(QT_QPA_PLATFORM="offscreen", NMSDK_LLM_ENABLE="0")
        for var in ("HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA", "XDG_CONFIG_HOME",
                    "XDG_CACHE_HOME", "TEMP", "TMP", "TMPDIR"):
            self.env[var] = str(base)
        self.reference = list(ROW.iter_unpack(read_archive(args.archive)))

    def copy(self, tag, name="Fig5"):
        folder = self.base / tag / name
        folder.mkdir(parents=True)
        for key, data in self.files.items():
            (folder / key).write_bytes(data)
        return folder / "project.ini"

    def run(self, *args, code=None, marker="", cwd=None, data=b"", **env):
        if code is not None:
            env[ENV] = code
        proc = subprocess.run([self.exe, *args], env=dict(self.env, **env), cwd=cwd or self.base, timeout=90,
                              input=data, capture_output=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        require(proc.returncode == 0, f"{args[0]} returned {proc.returncode}: {proc.stderr[-320:]!r}")
        lines = [s for s in proc.stdout.splitlines() if s.startswith(b"NM08-")]
        require(len(lines) == int(bool(marker)) and b"NM08-" not in proc.stderr,
                f"Unexpected receipt count in {args[0]}")
        if marker:
            line, = lines
            require(line.startswith(marker.encode()), "Wrong receipt kind")
            return line.decode("ascii")
        return proc.stdout

    def direct(self, code, name="Study 01"):
        ini = self.copy(name)
        check = self.run("--check-config", ini, code=code, marker="NM08-C1.")
        require(not (ini.parent / "StatisticLog").exists(), "Validation started a calculation")
        run = self.run("--config", ini, *RUN, code=code, marker="NM08-R1.")
        require(fig5(ini.parent) == self.files, "Console changed initial conditions")
        hashes = output(ini.parent)
        for signal in hashes:
            path = ini.parent / "StatisticLog" / (signal + ".Output.txt")
            with path.open(encoding="utf-8-sig") as src:
                check_signal(signal, src, self.reference)
        a, b = check.split("."), run.split(".")
        require(len(a) == 4 and len(b) == 5 and int(a[1]) <= int(b[1]) < int(b[2]), "Invalid receipt clocks")
        require(re.fullmatch("[a-f0-9]{64}", a[2]), "Invalid project binding")
        require(b[3] == worker.sha("".join(hashes[n] for n in ("PGenerator", "CSNM", "IaF")).encode()),
                "Unbound output file")
        for line in (check, run):
            raw, seal = line.rsplit(".", 1)
            require(seal == worker.sha("\n".join((code, a[2], raw)).encode()), "Checksum mismatch")
        return dict(check=check, run=run, files=hashes, ini=ini)

    def exclusions(self, code, prior):
        ini = prior["ini"]
        self.run("--check-config", ini, code=code)
        self.run("--config", ini, *RUN, code=code)
        altered = self.copy("changed")
        with (altered.parent / "README.md").open("ab") as out:
            out.write(b"\n")
        self.run("--check-config", altered, code=code)
        clean = self.copy("unrequested")
        self.run("--check-config", clean)
        self.run("--check-config", clean, code="not-a-code")
        self.run("--validate-config", clean, code=code)
        self.run("--config", clean, *RUN)
        require(output(clean.parent) == prior["files"], "Changed ordinary outputs")

        # Compare actual service invocations with and without the course variable.
        records = []
        for i, token in enumerate((None, code), 1):
            validation = self.copy(f"job{i:02}", "validation-80dfce99-67d1-4bf1-98f2-82256b7ab480")
            checked = self.run("--check-config", validation, cwd=validation.parent, code=token)
            caps = self.base / f"caps{i:02}"
            caps.mkdir()
            probe = self.run("--portal-capabilities", caps, code=token)
            require((caps / "capabilities.json").is_file(), "No local worker capabilities")
            project = self.copy(f"lab{i:02}")
            folder = project.parent.parent / "trace"
            folder.mkdir()
            lab = self.run("--config", project, "--neuron-lab", code=token, data=b"stop\n",
                           NMSDK_LAB_OUTPUT=str(folder))
            require(b"LAB READY" in lab, "Missing lab handshake")
            job = self.base / str(40 + i)
            files = {name: self.files[name] for name in worker.FILES}
            request = worker.prepare(job, files, sha(self.exe), False)
            identity = dict(version=1, runId=job.name, instanceId="4", channelId="1")
            worker.control(job, identity, request, "run", None)
            text = self.run("--portal-run", job, cwd=job, code=token)
            trace = worker.verify(job, identity, request, "completed", None, [], {})
            records.append((checked, probe, sha(caps / "capabilities.json"), lab, text, worker.sha(trace)))
        require(records[0] == records[1], "Course variable changed service stdout or the worker trace")
        return ["stale validation", "stale run", "changed input", "normal check", "malformed code", "alias",
                "normal run", "queue check", "capabilities", "lab", "fixed worker"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("console", "project", "archive"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    args.console = args.console.resolve(strict=True)
    with DesktopTemp(prefix="nm-direct-") as folder:
        trial = Trial(Path(folder).resolve(), args)
        code = secrets.token_hex(16)
        result = trial.direct(code)
        negative = trial.exclusions(code, result)
        print(json.dumps(dict(status="passed", console=sha(trial.exe), files=result["files"],
                              rows=3200, exclusions=negative), indent=2))


if __name__ == "__main__":
    main()
