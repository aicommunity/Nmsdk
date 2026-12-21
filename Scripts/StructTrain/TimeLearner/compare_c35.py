"""C35. Second first-use comparison of both mode 19 learners without a spacing condition."""
import json
from pathlib import Path
import sys
from . import allocate_c35
from .compare_c28 import compare_stage
from .compare_c33 import transformed


def compare(root,tmp):
    q=compare_stage(root,tmp,allocate_c35,'C35','C34')
    q['conditional']=False
    q['stem_exposure']=transformed(root,'A-policy',q['results']['A-policy'])
    return q


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
