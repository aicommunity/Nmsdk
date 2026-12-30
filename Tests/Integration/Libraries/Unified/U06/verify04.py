"""Paired cold native measurements before edits and after each removal."""
import sys
import gzip
import json
from pathlib import Path
from samples import examples, trials
from native import process


def read(idx, tag):
    with gzip.open(f"work/chain-part04/{idx:03}-{tag}.json.gz") as f:
        return json.load(f)


def main(action, group):
    assert group == "part04"
    folder = Path("work/native-part04")
    if action == "prepare":
        folder.mkdir()
    for i, tag, times in examples(group):
        if i != 1:
            break
        data = read(i, tag)
        for family in ("chain", "active"):
            old = [tuple(row) for row in data["old"]]
            _, train, test = trials(old, 401 if family == "chain" else 12, second=family == "chain")
            for key, model in data[family]["models"].items():
                name = f"01-{tag}-{family}-{key}"
                seq = [(k, 1., train[k][0]) for k in ("old", "new", "both")]
                if family == "chain":
                    seq.append(("next", 1., train["next"][0]))
                seq += [("fire"+k, model["tested"], x) for k, (x, _) in test.items()]
                process(action, folder, name, model["graph"], seq)
                if tag == "six" and key in ("two", "undo02", "shift"):
                    process(action, folder, name+"-cold", model["graph"], seq)


if __name__ == "__main__":
    main(*sys.argv[1:])
