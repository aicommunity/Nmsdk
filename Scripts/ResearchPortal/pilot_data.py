"""Prepare only the approved pilot data, and verify an unpacked data directory."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import zlib

from inventory import json_object, require

ROOT = Path(__file__).resolve().parents[2]
APPROVED = ROOT / "Docs/ResearchPortal/PilotData.json"


def encoded(data):
    return (json.dumps(data, sort_keys=True, separators=(",", ":"), ensure_ascii=False) + "\n").encode()


def extract(root):
    configs = root / "Bin/Configs"
    lab = configs / "NeuronLab/References"
    meta = json.loads((lab / "Fig5.json").read_bytes(), object_pairs_hook=json_object)
    payload = (lab / "Fig5.dat").read_bytes()
    require(len(payload) > 4 and int.from_bytes(payload[:4], "big") == 3200*9*8,
            "wrong Fig5 dimensions")
    require(sha256(payload).hexdigest() == "e7df9ac4ae9dc050b42a0226b72cf6d489fe98877ef28bfdeae2ee68aaee928f",
            "Fig5 archive changed")
    raw = zlib.decompress(payload[4:])
    require(sha256(raw).hexdigest() == "a88cabeda92d1306e223a7fec1ae7b6cae523ff6ffc1f084483c9f0803e2495e",
            "unknown Fig5 content")
    # Never bundle a whole configuration, source catalog or research ledger.
    header = {k: meta[k] for k in ("kind", "version", "hz", "rows", "columns", "sha")}
    require(header["kind"] == "archive" and header["version"] == 1 and
            header["hz"] == 8000 and header["rows"] == 3200 and len(header["columns"]) == 9,
            "wrong Fig5 metadata")
    catalog = json.loads((configs / "StructuralTraining/Catalog/catalog.json").read_bytes(), object_pairs_hook=json_object)
    iris, = [p for p in catalog["projects"] if p["name"] == "Iris2022"]
    require(iris["protocol"] == 4 and iris["compatibility"] == 2 and
            iris["target"] == "51" and iris["additional"] == "61", "wrong Iris protocol")
    errors, = [v["value"] for r in iris["references"] if r["kind"] == "paper"
               for v in r["values"] if v["key"] == "series"]
    records = [{key: stage[key] for key in ("bits", "D", "S")} for stage in iris["recorded"]]
    require(len(records) == len(errors) == 14, "incomplete Iris2022")
    for record, total in zip(records, errors):
        bits = record["bits"]
        require(len(bits) == 150 and set(bits) == {"0", "1"} and
                sum((bit == "1") != (50 <= i < 100) for i, bit in enumerate(bits)) == total,
                "inconsistent object responses")
        require(all(len(record[k]) == 5 and all(type(v) is int and v > 0 for v in record[k])
                    for k in ("D", "S")), "invalid Iris structure")
    return {"Fig5.json": encoded(header), "Fig5.dat": payload,
            "Iris2022.json": encoded(dict(kind="archive", version=1, initial=51, additional=61,
                                          publishedErrors=errors, authorRecords=records))}


def validate(files, manifest):
    expected = manifest["files"]
    require(manifest["schema"] == 1 and manifest["scope"] == "archived-measurements" and
            set(files) == set(expected) == {"Fig5.json", "Fig5.dat", "Iris2022.json"},
            "unexpected or missing data file")
    for name, content in files.items():
        require(sha256(content).hexdigest() == expected[name], "unapproved content: " + name)


def check_directory(path, manifest):
    require(not path.is_symlink() and path.is_dir() and
            not getattr(path, "is_junction", lambda: False)(), "expected a real data directory")
    entries = list(path.iterdir())
    require(all(p.is_file() and not p.is_symlink() for p in entries),
            "expected regular files only")
    require({p.name for p in entries} == set(manifest["files"]), "unexpected or missing data file")
    validate({p.name: p.read_bytes() for p in entries}, manifest)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--out", type=Path, help="new directory for the two archives")
    mode.add_argument("--check", type=Path, help="verify an extracted pilot data directory")
    args = parser.parse_args()
    manifest = json.loads(APPROVED.read_bytes(), object_pairs_hook=json_object)
    if args.check:
        check_directory(args.check, manifest)
    else:
        files = extract(ROOT)
        validate(files, manifest)
        if args.out:
            args.out.mkdir(parents=True, exist_ok=False)
            for name, content in files.items():
                with (args.out / name).open("xb") as f:
                    f.write(content)
            check_directory(args.out, manifest)
    print("Approved pilot data only: Fig5, Iris2022")


if __name__ == "__main__":
    main()
