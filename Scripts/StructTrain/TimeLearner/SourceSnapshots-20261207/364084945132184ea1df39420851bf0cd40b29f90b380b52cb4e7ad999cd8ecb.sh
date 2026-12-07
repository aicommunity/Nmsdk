set -euo pipefail
data=/home/user/timelearner-refactor
out=$data/readbacks/s10-compact-publication-elder1-a1
gate=$data/readbacks/s10-compact-bundle-elder1-a3
cache=/home/user/timelearner-refactor/source-order-fixed-a1
pub=$data/publish-compact-native-elder1-a3
rel=Reports/StructTrain/TimeLearner/s10-compact-native-elder1-a3
branch=codex/s10-compact-native-elder1-a3
trap 'status=$?; printf "%s\n" "$status" > "$out/process-exit-status.txt"' EXIT
while ! test -f "$gate/process-exit-status.txt"; do
 pid=$(cat "$gate/supervisor.pid")
 kill -0 "$pid"
 ps -p "$pid" -o args= | grep -F "$gate/runner.sh" >/dev/null
 sleep 10
done
test "$(cat "$gate/process-exit-status.txt")" = 0
git -C "$cache" worktree add --detach --no-checkout "$pub" 675cc30bd3bbeddb2cda52d7e6b1df9c79f63b80 >> "$out/git.log" 2>&1
git -C "$pub" read-tree HEAD
git -C "$pub" sparse-checkout init --no-cone
printf '/%s/\n' "$rel" | git -C "$pub" sparse-checkout set --no-cone --stdin
git -C "$pub" checkout -b "$branch" >> "$out/git.log" 2>&1
PUB="$pub" REL="$rel" DATA="$data" python3 -u - <<'PY' > "$out/prepare.log" 2>&1
import os,json,hashlib,gzip,shutil,subprocess
from pathlib import Path
pub=Path(os.environ["PUB"]);rel=os.environ["REL"];source=Path(os.environ["DATA"])/"readbacks/s10-compact-bundle-elder1-a3"
r=json.loads((source/"validation.json").read_text())
assert r["root"]=="675cc30bd3bbeddb2cda52d7e6b1df9c79f63b80"
assert (r["tests"],r["skips"],r["failures"],r["errors"])==(10,0,0,0)
e=json.loads((source/"extracted-evidence.json").read_text())
assert (e["tests"],e["skips"],e["failures"],e["errors"])==(5,0,0,0)
a=json.loads((source/"archive-identity.json").read_text())
assert a["same_primary_archive_as_a1"] and a["cli_budget_exit"]==2 and a["no_rejected_output_created"]
dest=pub/rel;dest.mkdir(parents=True)
shutil.copytree(source/"primary-bundle",dest/"primary-bundle")
size=sum(p.stat().st_size for p in (dest/"primary-bundle").rglob("*") if p.is_file())
assert size<10*1024**2,("unexpected heavy bundle for these two-input fixtures",size)
assert len(list((dest/"primary-bundle").rglob("*.png")))==6
assert not list((dest/"primary-bundle").rglob("*.pdf")) and not list((dest/"primary-bundle").rglob("*.svg"))
for name in ("validation.json","pack.json","verify.json","extract.json","archive-identity.json","extracted-evidence.json","budget-control.json","process-exit-status.txt","python.log","pack.log","verify.log","extract.log","extracted-evidence.log","checkout.log","runner.sh"):
 p=source/name
 target=dest/(name+".gz" if p.suffix in (".log",".sh") else name)
 target.write_bytes(gzip.compress(p.read_bytes(),mtime=0) if p.suffix in (".log",".sh") else p.read_bytes())
history=dest/"history";history.mkdir()
for attempt in ("a1","a2"):
 origin=source.with_name(source.name[:-2]+attempt);folder=history/attempt;folder.mkdir()
 for name in ("validation.json","process-exit-status.txt","python.log","pack.json"):
  p=origin/name
  if p.exists():
   target=folder/(name+".gz" if p.suffix==".log" else name)
   target.write_bytes(gzip.compress(p.read_bytes(),mtime=0) if p.suffix==".log" else p.read_bytes())
checksums=json.loads((dest/"primary-bundle/SHA256SUMS.json").read_text())
for name,sha in checksums.items():assert hashlib.sha256((dest/"primary-bundle"/name).read_bytes()).hexdigest()==sha,name
manifest=json.loads((dest/"primary-bundle/manifest.json").read_text())
(dest/"README.md").write_text("# Compact native evidence: elder1\n\nProducer data, models/configurations and terminal/runtime/source provenance are preserved losslessly in primary-bundle/primary.tar.gz, with per-file raw SHA256 and six source-bound selected PNG figures. Full SVG/PDF/PNG reports remain reproducible M40 cache. Source 675cc30bd3bbeddb2cda52d7e6b1df9c79f63b80 passed 10/10 archive/corruption/metadata/path/budget tests plus 5/5 real learned/stopped/warm evidence checks after extraction, no skips/errors/failures. Actual pack/verify/extract CLI completed; a one-byte pack budget failed with status 2 before creating output. Raw archive SHA is identical to A1 used for the separate full-cache regeneration job.\n\nThe archive retains all 338 actual probes and 507 trial-soma pairs from the 51-case A3 fixture suite. No native model was rerun. Run bundle verify/extract and the recorded renderer recipe to recreate the full report. The full regeneration receipt is separate and remains pending until recorded. Earlier archive checks A1 8/8 and A2 9/9 are preserved as scoped history. Neither a compact bundle nor selected figures imply scientific PASS, global visual acceptance or full refactoring-stage completion.\n")
(dest/"bundle.json").write_text(json.dumps({"kind":"timelearner_compact_native_publication","schema_version":1,"host":"elder1","source_root":r["root"],"archive_tests":10,"extracted_evidence_tests":5,"primary_bundle_bytes":size,"archive_sha256":a["archive_sha256"],"trials":338,"trial_soma_pairs":507,"selected_figures":6,"full_cache_regeneration_pending":True,"scientific_verdict":None,"global_visual_acceptance":False},indent=2)+"\n")
hashes={p.relative_to(dest).as_posix():hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(dest.rglob("*")) if p.is_file()}
(dest/"SHA256SUMS.json").write_text(json.dumps(hashes,indent=2)+"\n")
subprocess.run(["git","-C",str(pub),"add","--sparse",rel],check=True)
paths=subprocess.check_output(["git","-C",str(pub),"diff","--cached","--name-only","HEAD"],text=True).splitlines()
assert paths and all(p.startswith(rel+"/") for p in paths)
print(json.dumps({"stored_hashes":len(hashes),"primary_bundle_bytes":size,"archive_bytes":manifest["archive"]["bytes"],"only_report_paths":len(paths)}))
PY
git -C "$pub" -c user.name="TimeLearner Agent" -c user.email="timelearner-agent@localhost" commit -m "Publish compact lossless native evidence for elder1" >> "$out/git.log" 2>&1
git -C "$pub" diff --name-only 675cc30bd3bbeddb2cda52d7e6b1df9c79f63b80 HEAD > "$out/diff-paths.txt"
REL="$rel" DIFF="$out/diff-paths.txt" python3 - <<'PY'
import os
from pathlib import Path
paths=Path(os.environ["DIFF"]).read_text().splitlines()
assert paths and all(p.startswith(os.environ["REL"]+"/") for p in paths)
PY
git -C "$pub" -c push.recurseSubmodules=no push git@github.com:aicommunity/Nmsdk.git HEAD:refs/heads/"$branch" >> "$out/git.log" 2>&1
git -C "$pub" rev-parse HEAD > "$out/published-head.txt"
