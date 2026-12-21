"""Reconstruct the first unconditioned assignment of the D395 staged learner."""
import json
from pathlib import Path
import sys
from . import allocate_c29
from .compare_c28 import compare_stage


def compare(root,tmp):
    return compare_stage(root,tmp,allocate_c29,'C29','C28')


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
