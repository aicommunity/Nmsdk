"""Bounded complete Job PID queries for controller OwnedWorker instances.

Incomplete success replies grow the buffer as documented by Microsoft.
Only assigned==present is returned; exhaustion/errors never mean empty.
Frozen SDK files and native execute() backend instances are not changed.
"""
import ctypes
import time


def members(api,job,observations=None,*,maximum_rounds=4,clock=time.monotonic,pause=time.sleep):
    deadline=clock()+1.
    for round_index in range(maximum_rounds):
        for capacity in (16,64,256):
            data=ctypes.create_string_buffer(8+capacity*ctypes.sizeof(ctypes.c_size_t));needed=api.W.DWORD()
            success=bool(api.query_job(job,3,data,ctypes.sizeof(data),ctypes.byref(needed)))
            error=0 if success else ctypes.get_last_error()
            assigned,present=(api.W.DWORD*2).from_buffer(data)
            row=dict(round=round_index,capacity=capacity,success=success,winerror=error,
                assigned=int(assigned),present=int(present))
            if observations is not None:
                if len(observations)>=128:raise RuntimeError('bounded_job_membership_observation_budget')
                observations.append(row)
            if not success:
                if error==234:continue
                api.check(False)
            if not (0<=present<=assigned and present<=capacity):
                raise RuntimeError('bounded_job_membership_malformed_reply')
            if present==assigned:
                return list((ctypes.c_size_t*present).from_buffer(data,8))
        if clock()>=deadline:break
        pause(.01)
    raise RuntimeError('bounded_job_membership_complete_query_unavailable')


def install(worker,observations=None):
    """One outer controller instance; no class/global/native backend patch."""
    api=worker.api
    api.pids=lambda job:members(api,job,observations)
    return worker
