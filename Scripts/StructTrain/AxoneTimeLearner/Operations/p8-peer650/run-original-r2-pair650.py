"""First execution of the two original647 managed R2 schedule conditions."""
from pathlib import Path
import sys
sys.dont_write_bytecode = True
OWN = Path(r'C:\Projects\nmsdk-axone-control\p8-peer650-source-01')
sys.path.insert(0,str(OWN))
from p8_original_r2_dispatch import main
if __name__ == '__main__': raise SystemExit(main(OWN,650,'dispatch'))
