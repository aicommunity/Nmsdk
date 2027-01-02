"""Run the five Fig5 controls against the fixed trace from the same laboratory session."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import fig5_signals


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("driver", "gui", "console", "project", "portal", "dispatcher", "archive", "out"):
        parser.add_argument("--" + key, type=Path, required=key != "out")
    args = parser.parse_args()
    args_by_key = {key: value.resolve(strict=True) for key, value in vars(args).items() if key != "out"}
    scripts = Path(__file__).resolve().parent

    def execute(name, keys, destination):
        cmd = [sys.executable, "-B", str(scripts / name)]
        for key in keys:
            cmd.extend(["--" + key, str(args_by_key[key])])
        cmd.extend(["--out", str(destination)])
        result = subprocess.run(cmd, stdout=subprocess.PIPE, timeout=300)
        if result.returncode:
            sys.stderr.buffer.write(result.stdout[-4096:])
            result.check_returncode()

    with tempfile.TemporaryDirectory(prefix="nm-f5-") as private:
        root = Path(private) if args.out is None else args.out.resolve()
        if args.out is not None:
            if args_by_key["project"] in root.parents:
                parser.error("Use a new folder outside the Fig5 project")
            root.mkdir(parents=True, exist_ok=False)
        common = ("portal", "dispatcher", "console", "project")
        execute("fig5_lab.py", (*common, "gui", "driver"), root / "lab")
        execute("fig5_pairs.py", common, root / "pairs")
        result = fig5_signals.verify(args_by_key["archive"], root / "pairs", root / "lab/fixed/trace.bin")
        with (root / "fig5-signals.json").open("x", encoding="utf-8") as file:
            json.dump(result, file, ensure_ascii=False, indent=2, allow_nan=False)
            file.write("\n")
        print("Verified archive, laboratory, reopening, both pulses and five independent replay pairs.")


if __name__ == "__main__":
    main()
