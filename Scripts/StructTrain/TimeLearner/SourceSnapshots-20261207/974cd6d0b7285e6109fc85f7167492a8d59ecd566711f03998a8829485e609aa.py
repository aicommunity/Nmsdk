from pathlib import Path
import json
root=Path('C:/Projects/TimeLearnerWorker/jobs/windows-branch-count-m4-a3/train/native')
items=list(root.rglob('*'));files=[p for p in items if p.is_file()];matched=list(root.glob('**/*.*'))
print(json.dumps(dict(directories=[str(p.relative_to(root)) for p in items if p.is_dir()],
    total_regular_files=len(files),total_bytes=sum(p.stat().st_size for p in files),
    glob_match_count=len(matched),glob_contains_only_files=all(p.is_file() for p in matched),
    glob_covers_every_actual_file=set(matched)==set(files),
    omitted=[str(p.relative_to(root)) for p in files if p not in matched],
    extension_counts={ext:sum(p.suffix==ext for p in files) for ext in sorted({p.suffix for p in files})},
    original_Train_not_restarted=True)))
