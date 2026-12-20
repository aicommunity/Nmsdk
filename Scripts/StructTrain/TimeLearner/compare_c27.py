"""Reconstruct C27 using the frozen C27 protocol and the shared native reader."""
from pathlib import Path
import json
import sys
from . import allocate_c27
from .compare_c25 import compare_trial


def compare(root,tmp):
    return compare_trial(root,tmp,allocate_c27,'C27','C26')


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
