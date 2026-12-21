"""Compare both training policies with six baselines."""
import json
from pathlib import Path
import sys
from . import allocate_c32
from .compare_c28 import compare_stage


def compare(root,tmp):
    return compare_stage(root,tmp,allocate_c32,'C32','C31')


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
