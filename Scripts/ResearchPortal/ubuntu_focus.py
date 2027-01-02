"""Verify GNOME virtual monitor captures and keyboard focus against UbuntuRuntime.json."""
import argparse
import hashlib
import json
from pathlib import Path
import struct

DOC = Path(__file__).resolve().parents[2] / "Docs/ResearchPortal"


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify(root):
    runtime = json.loads((DOC / "UbuntuRuntime.json").read_bytes())
    summary = {}
    for version, scale in (("22.04", 1), ("24.04", 1.25), ("26.04", 1.5)):
        run = root / ("key" + version[:2] + "05")
        folder = run / "results"
        meta = folder / "status.json"
        s = json.loads(meta.read_bytes())
        ref = runtime["ubuntu"][version]
        if not (s["completed"] is True and s["automated"] is True and s["manual"] is False
                and s["guest"] == [version, ref["glibc"]] and s["binaries"] == ref["binaries"]
                and s["source"]["designer"] == ref["designer"]["inputs"]
                and s["wm"] == "39a6032a6c4db17b9ca939e06f01125d2315ccfd32427d6369ead90776bee71c"
                and s["xwayland"] == "standalone" and s["nativeWayland"] is False
                and s["physicalScale"] == s["display"][1][0][2] == scale
                and s["displaySize"] == f"{int(1920/scale)}x{int(1080/scale)}"
                and len(s["events"]) == len(s["keyboard"]) == 4):
            raise ValueError(f"{version} environment")
        hashes = []
        for i, target in enumerate(("watch", "designer", "watch", "designer")):
            frame = s["events"][i]
            state = s["keyboard"][i]
            window = state["windows"][target]
            path = folder / "shots" / f"{i:02}-view.png"
            if not (window["visible"] is True and state["focus"] == window["id"]
                    and frame["focus"] == "_NET_ACTIVE_WINDOW(WINDOW): window id # " + state["focus"]
                    and frame["file"] == "shots/" + path.name and frame["sha256"] == digest(path)
                    and path.read_bytes()[:24] == b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR" + struct.pack(">II", 1920, 1080)):
                raise ValueError(f"{version} frame {i}")
            hashes.append(frame["sha256"])
        if hashes[:2] != hashes[2:] or hashes[0] == hashes[1]:
            raise ValueError(f"{version} repeated views differ or never changed")
        summary[version] = dict(scale=scale, logical=s["displaySize"], watch=hashes[0],
                                designer=hashes[1], status=digest(meta),
                                driver=digest(run / "guest.py"), desktop=digest(run / "desktop.py"))
    return dict(ubuntu=summary, runtime=digest(DOC / "UbuntuRuntime.json"), manual=False,
                cleanSystem=False, sequence=["watch", "designer", "watch", "designer"])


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
    elif report != json.loads((DOC / "UbuntuFocus.json").read_bytes()):
        raise ValueError("Different capture series")
    print("Three keyboard sequences and twelve full-screen captures verified.")
