"""Prediction from the archived geometry only, before reading U05.02 native traces."""
from pathlib import Path
import json
import sys
import numpy as np
from equations import read_paths, predict, ADDRESSES
from audit import stimuli


def main(root):
    root.mkdir()
    predictions = {}
    for mode in "IFDSRAH":
        for i in range(1, 5):
            ident = f"{mode}{i:02d}"
            paths = read_paths(Path("../U05/work/series01")/ident/"paths.tsv")
            rows = stimuli(i)[0]
            def value(label):
                levels = {addr: data.tobytes() for addr, data in zip(ADDRESSES, rows[label], strict=True)}
                return predict(paths, levels)[0]
            primary = value(f"refP{i}")
            hi = float(max(primary[520:1021]))
            lo = max(float(max(primary[:520])), float(max(primary[1021:])),
                     *(float(value(key).max()) for key in ("lineA", "lineB", "quiet")))
            peaks = [float(value(f"drop{j+1}").max()) for j in range(6)]
            raised = max([lo, *peaks])
            def threshold(lower):
                half = (hi + lower) / 2
                return half if lower < half < hi else 1.
            triple = [lo, hi, threshold(lo), raised, hi, threshold(raised)]
            (root/ident).mkdir()
            (root/ident/"threshold.tsv").write_text("\t".join(map(str, triple))+"\n")
            predictions[ident] = dict(bounds=triple, partial=peaks)
    with (root/"prediction.json").open("x") as stream:
        json.dump(predictions, stream, indent=2, allow_nan=False)
        stream.write("\n")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
