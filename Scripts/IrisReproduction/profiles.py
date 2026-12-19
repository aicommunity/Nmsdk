"""Reconstruct equivalent inputs on copies. No change to a shared physical model."""

import re
import shutil
import sys

from check import base, run, work


def inactive(dst, keep=4, src=None):
    if dst.exists():
        return dst
    shutil.copytree(src or base / "iris-mean", dst)
    for f in ("Model_00.xml", "Parameters_00.xml"):
        p = dst / f
        text = p.read_text(encoding="utf-8-sig")
        start = text.index("<Dendrite1_12 Class")
        end = text.index("</Dendrite1_12>", start)
        for k in range(22, keep, -1):
            i = text.index(f"<ExcSynapse{k} Class", start, end)
            j = text.index(f"</ExcSynapse{k}>", i, end)
            changed, n = re.subn(
                r"(<Activity [^>]+>)1(</Activity>)", r"\g<1>0\2", text[i:j]
            )
            assert n == 1
            text = text[:i] + changed + text[j:]
        p.write_text(text, encoding="utf8")
    return dst


if __name__ == "__main__":
    for label in sys.argv[1:]:
        test = inactive(work / "inputs" / label / "inactive", src=work / "subset")
        row = run(label, "inactive-screen", 2.1, save=True, src=test)
        if row["stages"][0]["bits"] == "000":
            row = run(
                label,
                "inactive-full",
                101,
                save=True,
                src=inactive(work / "inputs" / label / "inactive-full"),
            )
        print(row["stages"], flush=True)
