"""Keep opaque PNG review copies in the already checked primary study archive."""
from pathlib import Path
import re


def review_png_destination(primary_root, job_id, output):
    root = Path(primary_root).absolute()
    if not re.fullmatch(r'[a-z0-9][a-z0-9_-]{0,179}', job_id):
        raise ValueError('review_png_invalid_job_id')
    target = root/'runs'/job_id/'review-PNG'
    supplied = Path(output).absolute()
    if supplied != target or root.resolve(strict=True) != root:
        raise ValueError('review_png_destination_requires_primary_run_cache')
    if target.exists() or target.is_symlink() or target.parent.resolve(strict=True) != target.parent:
        raise ValueError('review_png_destination_must_be_new_without_aliases')
    if any(p.is_symlink() or getattr(p, 'is_junction', lambda: False)() for p in (target, *target.parents)):
        raise ValueError('review_png_destination_alias')
    return target
