"""Resource accounting for isolated Linux NeuroModeler workers."""
import os
import subprocess
import sys
import time
import uuid


def run_id(series):
    return f"{series}/{uuid.uuid4().hex}"


def measured(command, *, timeout, **options):
    """Wait for this child only, including when several jobs run concurrently."""
    if sys.platform != "linux":
        raise RuntimeError("Linux wait4 required")
    start = time.monotonic()
    with subprocess.Popen(command, **options) as child:
        while True:
            pid, status, usage = os.wait4(child.pid, os.WNOHANG)
            if pid:
                break
            left = timeout - (time.monotonic() - start)
            if left <= 0:
                child.kill()
                child.wait()
                raise subprocess.TimeoutExpired(command, timeout)
            time.sleep(min(left, .05))
        child.returncode = os.waitstatus_to_exitcode(status)
        if child.returncode:
            raise subprocess.CalledProcessError(child.returncode, command)
        return dict(pid=pid, wall_s=time.monotonic()-start, user_s=usage.ru_utime,
                    system_s=usage.ru_stime, peak_kib=usage.ru_maxrss)
