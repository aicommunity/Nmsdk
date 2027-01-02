"""Run the displayed copy and reopen steps in private lab directories, with a launcher stub."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[2]
NODE = shutil.which("node")
BASH = shutil.which("bash") if os.name != "nt" else Path("C:/Program Files/Git/bin/bash.exe")
PWSH = shutil.which("pwsh")
EXPORT = """
import {readFileSync} from "node:fs";
const js=readFileSync(process.argv[1]).toString("base64");
const m=await import("data:text/javascript;base64,"+js);
const win=process.argv[2]==="win";
console.log(JSON.stringify({...m.installedCommands(win,"manifest"), repeat:m.repeatBoundary(win)}));
"""


@unittest.skipUnless(NODE, "Node.js is needed to read the lesson commands")
class DeveloperCommands(unittest.TestCase):
    def test_terminal_practice(self):
        from hashlib import sha256
        docs = ROOT / "Docs/ResearchPortal"
        data = json.loads((docs/"TerminalPractice.json").read_bytes())
        self.assertFalse(data["manual"] or data["releaseAuthorized"])
        self.assertEqual(data["before"], json.loads((docs/"SharedBuild.json").read_bytes())["webChanges"]
                         ["Portal/Content/course/course-developer.js"])
        self.assertEqual(data["after"], json.loads((docs/"PortalAssets.json").read_bytes())["files"]
                         ["/course-developer.js"])
        self.assertEqual(data["commands"]["linux"]["boundary"]["codes"], [0, 8, 0])
        signals = []
        for system in ("windows", "linux"):
            history = json.loads((docs/(system.title()+"PracticeFull.json")).read_bytes())["cases"]
            log = lambda k: (history[k]["gui"]["signal"] if system == "windows"
                             else history[k.title()]["gui"]["signal"])
            signals.append([log("control"), log("half")])
            actual = data["commands"][system]
            self.assertTrue(actual["copied"])
            self.assertEqual(actual["signal"], log("control"))
            blocks = json.loads(subprocess.check_output(
                [NODE, "--input-type=module", "-e", EXPORT, ROOT/"App/ResearchPortal/web/course-developer.js",
                 "win" if system == "windows" else "linux"]))
            self.assertEqual(actual["blocks"], {k:sha256(blocks[k].encode()).hexdigest()
                                                for k in ("check", "run", "gui")})
        for browser in ("chromium", "firefox"):
            review = data["browsers"][browser]
            self.assertEqual(review["status"], "passed")
            self.assertEqual(review["signals"], signals)
            self.assertEqual(review["widths"], [320, 1360])
            self.assertTrue(review["keyboardPicker"] and review["localFilesOnly"])

    def exercise(self, platform, shell, program):
        commands = json.loads(subprocess.check_output(
            [NODE, "--input-type=module", "-e", EXPORT, ROOT/"App/ResearchPortal/web/course-developer.js", platform]))
        with tempfile.TemporaryDirectory(prefix="nm lab ") as name:
            folder = Path(name)
            sample = folder / "Sample01/Example01"
            sample.mkdir(parents=True)
            (sample / "project.ini").write_bytes(b"original")
            for key, block in commands.items():
                suffix = ".ps1" if platform == "win" else ".sh"
                path = folder / (key + suffix)
                path.write_text(block + "\n", encoding="utf-8", newline="\n")
                if platform != "win":
                    subprocess.run([*shell, "-n", path.name], cwd=folder, check=True)
            script = folder / ("test" + suffix)
            script.write_text(program, encoding="utf-8", newline="\n")
            run = subprocess.run([*shell, script.name], cwd=folder, capture_output=True, timeout=30)
            self.assertEqual(run.returncode, 0, (run.stdout, run.stderr))
            copy = folder / "Model02"
            self.assertEqual([p.name for p in copy.iterdir()], ["project.ini"])
            self.assertEqual((copy / "project.ini").read_bytes(), b"saved")
            self.assertEqual((sample / "project.ini").read_bytes(), b"original")
            self.assertEqual((folder / "calls").read_text().splitlines(), ["original", "saved"])

    @unittest.skipUnless(PWSH, "PowerShell not available")
    def test_powershell(self):
        self.exercise("win", [PWSH, "-NoProfile", "-NonInteractive", "-File"], r"""
$ErrorActionPreference = 'Stop'
foreach ($file in Get-ChildItem -Filter '*.ps1') {
    $errors = $null
    [void][System.Management.Automation.Language.Parser]::ParseFile($file.FullName, [ref]$null, [ref]$errors)
    if ($errors) { throw $errors[0] }
}
function cmake { $global:LASTEXITCODE = $script:buildStatus }
function ctest { Add-Content -LiteralPath 'tested' -Value 'yes'; $global:LASTEXITCODE = 8 }
$script:buildStatus = 2
try { . ./repeat.ps1; throw 'missed build failure' } catch { if ($_.Exception.Message -ne 'build') { throw } }
if (Test-Path tested) { throw 'ran stale program' }
$script:buildStatus = 0
if ((. ./repeat.ps1) -ne 'CTest = 8' -or !(Test-Path tested)) { throw 'lost CTest result' }
$Lab = (Get-Location).Path
$Base = @('test')
$Launcher = {
    if (($args -join '|') -ne "test|developer-gui|--|--scenario|designer|--config|$Lab/Model02/project.ini") {
        throw 'wrong launch'
    }
    Get-Content -LiteralPath $args[-1] | Add-Content -LiteralPath calls
}
$NmStep21 = 1
try { . ./gui.ps1 } catch { if ($_ -notmatch 'практикума') { throw } }
if (Test-Path Model02) { throw 'early copy' }
$NmStep21 = 2
. ./gui.ps1
. ./reopen.ps1
[IO.File]::WriteAllText("$Lab/Model02/project.ini", 'saved')
try { . ./gui.ps1; throw 'duplicate copy' } catch { if ($_.Exception.Message -ne 'Model02') { throw } }
. ./reopen.ps1
""")

    @unittest.skipUnless(BASH and Path(BASH).is_file(), "Bash not available")
    def test_bash(self):
        self.exercise("linux", [BASH, "--noprofile", "--norc"], r"""
set -eu
cmake() { return "$build"; }
ctest() { echo yes >> tested; return 8; }
build=2
if source repeat.sh; then exit 7; fi
[[ ! -e tested ]]
build=0
rc=0
source repeat.sh >status || rc=$?
[[ $rc == 8 && $(cat status) == "CTest = 8" && $(cat tested) == yes ]]
LAB=$PWD
BASE=(test)
LAUNCHER=observe_launch
observe_launch() {
    [[ $# == 7 && $1 == test && $2 == developer-gui && $3 == -- &&
       $4 == --scenario && $5 == designer && $6 == --config && $7 == "$LAB/Model02/project.ini" ]] || exit 3
    printf '%s\n' "$(cat "$7")" >> calls
}
NM_STEP21=1
if source gui.sh; then exit 5; fi
[[ ! -e Model02 ]]
NM_STEP21=2
if source reopen.sh; then exit 6; fi
source gui.sh
source reopen.sh
printf saved > Model02/project.ini
if source gui.sh; then exit 4; fi
source reopen.sh
""")
