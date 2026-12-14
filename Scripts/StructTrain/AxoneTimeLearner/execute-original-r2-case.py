"""Only a retained original-R2 cohort may invoke this owned child entry."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
OWN = Path(__file__).parent
sys.path.insert(0,str(OWN))
from p8_original_r2_dispatch import case_worker
if __name__ == '__main__':
    if sys.argv[1:] != ['--worker']: raise SystemExit('owned worker invocation required')
    raise SystemExit(case_worker(OWN,Path(__file__)))
