"""Crash a private service coordinator; used only by actual process tests."""
import argparse
from pathlib import Path
import os
import sys
import time

sys.path.insert(0,str(Path(__file__).resolve().parents[3]))
sys.path.insert(0,str(Path(__file__).resolve().parent))
from windows_group_reservation import GroupReservation, write
from windows_group_coordinator import GroupRun


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('registry','lock','release','ready'): parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args()
    registry = GroupReservation.create(args.registry,args.lock,disk_capacity_bytes=16*1024**2,
        memory_capacity_bytes=2*1024**3,coordinator_memory_bytes=512*1024**2,
        minimum_free_memory_bytes=1024**3,minimum_free_disk_bytes=1024**3)
    entry = Path(__file__).with_name('windows_worker_probe.py')
    workers = [dict(case_id='case_'+str(i),python=str(Path(sys.executable).resolve()),entry=str(entry),arguments=['sleep'],
        memory_bytes=256*1024**2,maximum_processes=8,maximum_wall_seconds=30) for i in range(2)]
    with registry:
        run = GroupRun(registry,workers,2*1024**2)
        write(args.ready,{'group_id':run.manifest['group_id'],'workers':run.manifest['workers']},replace=True)
        deadline = time.monotonic()+15
        while not args.release.exists():
            if time.monotonic() > deadline: run.cancel(); raise TimeoutError('coordinator crash release missing')
            time.sleep(.025)
        os._exit(79)


if __name__ == '__main__':
    main()
