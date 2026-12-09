"""Owned operational P7 phase; actual published policy is required."""
from pathlib import Path
import sys
sys.dont_write_bytecode=True
sys.path.insert(0,r'C:\Projects\nmsdk-axone-control\p7-bound-control426-postflight-source-01')
from p7_control_operational_entry import main

if __name__=='__main__':raise SystemExit(main('postflight',Path(__file__)))
