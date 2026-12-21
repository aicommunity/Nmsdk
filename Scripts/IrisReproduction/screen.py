"""Small diagnostic subset. Include #51 and a known changed negative.
Never substitute the short sequence for the full, continuous test."""

import shutil
import sys

from check import base, run, work


def screen(label):
    src = work / "subset"
    src.mkdir(exist_ok=True, parents=True)
    for f in (base / "iris-mean").glob("*.*"):
        if f.name != "input_data.txt" and not (src / f.name).exists():
            shutil.copyfile(f, src / f.name)
    rows = (base / "iris-mean/input_data.txt").read_bytes().splitlines()
    (src / "input_data.txt").write_bytes(
        b"\r\n".join(rows[i - 1] for i in [51, 102, 61, 73, 53, 134, 1])
    )
    r = run(label, "screen", 2.1, save=False, src=src)
    print(label, r["stages"], flush=True)


if __name__ == "__main__":
    for key in sys.argv[1:]:
        screen(key)
