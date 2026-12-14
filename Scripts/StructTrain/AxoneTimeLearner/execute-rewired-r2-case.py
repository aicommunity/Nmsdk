"""Run one declared repaired-R2 child in its retained owned source directory."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
OWN=Path(__file__).resolve().parent
sys.path.insert(0,str(OWN))
import p8_rewired_r2_dispatch as dispatch
if __name__=='__main__':raise SystemExit(dispatch.case_worker(OWN,Path(__file__).resolve()))