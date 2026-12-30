"""Extract only the five pre-edit responses from U05.11 for integer replay."""
from pathlib import Path


def select(key):
    i = int(key[-2:])
    names = [f"refP{i}", *(f"corner{i}_{d}" for d in ("mm", "mp", "pm", "pp"))]
    values = {k: [] for k in names}
    with (Path("../U05-11/work/series11")/key/"before.tsv").open() as source:
        for row in source:
            label, tick, *signal = row.split()
            if label not in values:
                continue
            v = values[label]
            if len(v) != int(tick) or len(signal) != 6 or float(signal[-1]) not in (0., 1.):
                raise ValueError(key+" "+label)
            v.append(int(float(signal[-1])))
    result = [key]
    for v in values.values():
        if len(v) != 1600:
            raise ValueError(key+" incomplete probe")
        result.append(str(v.index(1) if 1 in v else 1600))
    return "\t".join(result)


if __name__ == "__main__":
    with Path("protocol/probes.tsv").open("x") as f:
        for gain in ("12", "16"):
            for i in range(1, 29):
                print(select(f"T{gain}{i:02d}"), file=f)
