"""Compatibility entry point restricted to canonical main AX conditions."""
from pathlib import Path
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
from run_main_axone_case import main

if __name__=='__main__':raise SystemExit(main(canonical_only=True))
