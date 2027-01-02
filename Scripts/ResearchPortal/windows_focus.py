"""Verify the private Win32 F6 trial for the 0.0.0.24 Fig5-F kit."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

DOC = Path(__file__).resolve().parents[2] / "Docs/ResearchPortal"
KIT = "da45884e94f35ce5f9a736d869bc06bdf18808ee1b272dc9dcee3b89236eceba"
EXE = "5389b8d41938ab06eb6c1d28c38cf594e25544be32737a78b4d8e282b5e0c0ff"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(root):
    results = {}
    widths = []
    for index, scale in enumerate(("1", "1.25", "1.5"), 1):
        folder = root / f"{index:02}"
        path = folder / "trial.json"
        s = json.loads(path.read_bytes())
        views = s["views"]
        if (s["archive"], s["exe"], s["scale"], len(views)) != (KIT, EXE, scale, 4):
            raise ValueError(f"{scale}: build or sequence")
        if views[:2] != views[2:] or views[0]["active"] == views[1]["active"] or views[0]["sha256"] == views[1]["sha256"]:
            raise ValueError(f"{scale}: inconsistent window return")
        pair = results[scale] = {"trial": digest(path)}
        for i, v in enumerate(views):
            target = ("watch", "designer")[i % 2]
            png = folder / f"view{i}.png"
            x, y, right, bottom = v["rect"]
            a, b, c, d = v["client"]
            if not (v["kind"] == target and v["active"] == v["focus"] > 0
                    and v["screen"] == [1920, 1080] and v["dpi"] == 120
                    and max(x, 0) <= a < c <= min(1920, right)
                    and max(y, 0) <= b < d <= min(1080, bottom)
                    and png.read_bytes()[:24] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + struct.pack(">II", right-x, bottom-y)
                    and digest(png) == v["sha256"]):
                raise ValueError(f"{scale}: focus, client bounds or frame {i}")
            pair[target] = dict(client=v["client"], sha256=v["sha256"])
        widths.append(pair["designer"]["client"][2] - pair["designer"]["client"][0])
    if not widths[0] < widths[1] < widths[2]:
        raise ValueError("Designer did not scale")
    return dict(archive=KIT, designer=EXE, driver=digest(root / "driver.py"),
                screen=[1920, 1080], dpi=120, qtScale=results,
                sequence=["watch", "designer", "watch", "designer"], manual=False, cleanSystem=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = verify(args.root)
    if args.out:
        with args.out.open("x", encoding="utf-8", newline="\n") as out:
            json.dump(report, out, indent=2)
            out.write("\n")
    elif report != json.loads((DOC / "WindowsFocus.json").read_bytes()):
        raise ValueError("Different capture series")
    print("Three keyboard sequences, twelve client rectangles and window captures verified.")
