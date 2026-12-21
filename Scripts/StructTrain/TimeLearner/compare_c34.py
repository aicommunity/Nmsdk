"""C34. Compare all admitted learners and count genuinely new stem sequences."""
import json
from pathlib import Path
import sys
from . import allocate_c34
from .compare_c28 import compare_stage
from .compare_packet_restricted import freeze_lines
from .packet_family_study import require,read


from .compare_c33 import transformed


def compare(root,tmp):
    q=compare_stage(root,tmp,allocate_c34,'C34','C33')
    q['conditional']=True
    q['stem_exposure']=transformed(root,'A-policy',q['results']['A-policy'])

    return q


if __name__=='__main__':
    print(json.dumps(compare(*map(Path,sys.argv[1:])),allow_nan=False,sort_keys=True,indent=2))
