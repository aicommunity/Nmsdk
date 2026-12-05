"""CLI for independent readback of the real P7 serial-plus-ten control."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from robustness_control_aggregate import main

if __name__ == '__main__':
    raise SystemExit(main())
