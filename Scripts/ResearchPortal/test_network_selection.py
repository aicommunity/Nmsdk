"""Rebuild the transferred model fingerprint and all server selection receipts."""
from copy import deepcopy
import json
from pathlib import Path
import re
import unittest

from network_inspect import check, project_id, require, sha


ROOT = Path(__file__).resolve().parents[2]
DOC = ROOT / "Docs/ResearchPortal"
PROJECT = ROOT / "Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5"
VARIANTS = {"two": "4ae0aae86e4acb5244ce8b69def03608ef7f4659ab8bf3238ac1b9574b0a5f4e",
            "three": "08e67e530272d6be02201eccbd5b97e1043adaef58bb16b6df43906df99b8dcb",
            "difference": 0.00450076951791}


def fingerprint(text):
    require(re.fullmatch("[0-9a-f]{64}", text), "Missing or malformed SHA-256")


def validate(proof):
    require(proof["checks"] == ["10.01"] and proof["status"] == "passed", "Scope changed")
    project = project_id(PROJECT)
    hosts = proof["hosts"]
    require(set(hosts) == {"local", "W15", "L11", "L12"}, "Missing host")
    for host, data in hosts.items():
        qt = {"L11": "5.15.3", "L12": "6.2.4"}.get(host, "5.15.2")
        require(data["signals"] == VARIANTS and data["qt"] == qt, "Changed model or environment")
        require(data["transport"] == dict(exchanges=11, delivered=5), "Transport checks missing")
        selection = data["selection"]
        tools = selection["binaries"]
        for binary in ("compute", "dispatcher", "portal", "console", "partial"):
            fingerprint(tools[binary])
        require(tools["console"] != tools["partial"], "Identical negative fixture")
        for key, engine, machine, missing in (("win", "console", "31", []),
                                               ("partial", "partial", "32", ["NArticleNeuron"])):
            item = selection[key]
            require(item["qt"] == qt and item["platform"] == ("Linux" if host.startswith("L") else "Windows"),
                    "Wrong server build")
            check(item, key, tools[engine], project, machine=machine, missing=missing, archived=True)
        require(selection["absent"] == "server_unavailable" and selection["other"] == "unknown_server" and
                selection["unlisted"] in ("server_unavailable", "server_identity", "invalid_server_reply"),
                "Unavailable or unauthorized server")
        browsers = data["browsers"]
        require(set(browsers) == (set() if host == "W15" else {"chromium", "firefox"}), "Browser coverage")
        for name, trial in browsers.items():
            commands = [dict(action="inspectServer", server=k) for k in ("win", "partial", "absent")]
            require(trial["rejected"] is True and trial["commands"] == commands, "Unexpected server selection")
            expected = {name+"-servers-"+p+".png" for p in
                        ("selection-320", "compatible-1280", "compatible-320", "missing-320", "unavailable-960")}
            require(set(trial["shots"]) == expected, "Missing browser state")
            for value in trial["shots"].values():
                fingerprint(value)
        fingerprint(data["selectionSha256"])
        if host != "local":
            require(len(data["evidence"]) == 2, "Remote summaries")
            for value in data["evidence"]:
                fingerprint(value)
    picture = hosts["local"]["browsers"]["chromium"]["shots"]["chromium-servers-compatible-1280.png"]
    require(sha(DOC/"Images/ServerSelection.png") == picture, "Illustration changed")
    series = proof["crossHost"]
    require(set(series) == {"dual01", "direct01"}, "Network path missing")
    for path, run in series.items():
        require(run["status"] == "passed" and run["series"] == ["11", "12", "11"] and
                run["unavailable"] == "server_unavailable", "No confirmed switch")
        require(("SSH" in run["path"]) == (path == "dual01"), "Wrong network route")
        for key in ("portal", "dispatcher"):
            require(run[key] == hosts["local"]["selection"]["binaries"][key], "Wrong client")
        for machine in ("11", "12"):
            record = run["servers"][machine]
            prior = hosts["L"+machine]["selection"]
            require(record["compute"] == prior["binaries"]["compute"], "Wrong service")
            check(record["report"], "l"+machine, prior["binaries"]["console"], project, machine=machine, archived=True)
            require(record["report"]["profileSha256"] == prior["win"]["profileSha256"], "Profile changed")
            fingerprint(record["serverCertificate"])
        fingerprint(run["sha256"])
    require(len({x["serverCertificate"] for run in series.values() for x in run["servers"].values()}) == 4,
            "Distinct certificates expected for both IPs and tunnel endpoints")
    offline = proof["localOnly"]
    require(offline["selection"] is False and offline["attemptDenied"] is True and offline["queueEmpty"] is True,
            "Local mode accidentally contacted a server")
    suite = proof["regression"]
    fingerprint(suite["logSha256"])
    tests = suite["tests"]
    require(len(tests) == len(set(tests)) == 39 and suite["python"] == 299, "Regression coverage")
    for name in ("Browsers", "Selection", "Segments", "MissingClass", "Transport"):
        require("ResearchPortal.Network."+name in tests, "Missing "+name)
    doc = (DOC/"ServerSelection.md").read_text(encoding="utf-8")
    require("0,00450076951791" in doc and "Images/ServerSelection.png" in doc, "Report mismatch")
    service, config = [json.loads(data) for data in re.findall(r"^```json\n(.*?)\n```$", doc, re.M | re.S)]
    example, = config["servers"]
    require(all(service[k] == example[k] for k in ("machine", "port", "address")) and
            service["members"][0]["member"] == example["member"], "Configuration examples disagree")


class ServerSelection(unittest.TestCase):
    def setUp(self):
        self.report = json.loads((DOC/"ServerSelectionChecks.json").read_bytes())

    def test_servers_and_project(self):
        validate(self.report)

    def test_lost_or_mixed_evidence(self):
        for mutate in (lambda p: p["hosts"]["L11"]["selection"]["partial"].update(compatible=True),
                       lambda p: p["hosts"]["L12"]["signals"].update(three=VARIANTS["two"]),
                       lambda p: p["hosts"]["local"]["browsers"]["firefox"].update(rejected=False),
                       lambda p: p["hosts"]["W15"]["selection"]["win"].update(projectSha256="a"*64),
                       lambda p: p["crossHost"]["direct01"]["servers"]["11"]["report"].update(machine="12"),
                       lambda p: p["crossHost"]["dual01"]["series"].pop()):
            proof = deepcopy(self.report)
            mutate(proof)
            with self.assertRaises(ValueError):
                validate(proof)


if __name__ == "__main__":
    unittest.main()
