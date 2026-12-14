"""Qualify repaired R2 source, data and complete guards; no Native or claims."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
OWN=Path(r'C:\Projects\nmsdk-axone-control\p8-peer680-source-01')
sys.path.insert(0,str(OWN))
import p8_rewired_r2_dispatch as dispatch
if __name__=='__main__':raise SystemExit(dispatch.main(OWN,680,'qualify'))