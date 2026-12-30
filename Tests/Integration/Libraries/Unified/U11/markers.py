"""Two marker channels. No class, target, or numerical interval input."""
from functools import lru_cache
import ctypes as C
from pathlib import Path
import numpy as np
from firing import from_prediction
from net import voltage
from physical import single

LO,HI=40,104
SLOTS=range(LO,HI+1)
reg=C.CDLL(str(Path(__file__).with_name("register.so").resolve()))
reg.capture.argtypes=[C.c_int]*4
reg.capture.restype=C.c_int


def bounds():
    trace=single((30,),1)
    p,q=sorted(trace,reverse=True)[:2]
    assert p>q
    return float((p+q)/2),float(p)


LOW,HIGH=bounds()
THETA=.5*(LOW+HIGH)


def detector(k):
    return dict(paths=[(1,k,1,1,k+1),(2,0,1,1,1)],theta=THETA)


def stimulus(a,b):
    return {1:[a] if a>=0 else [],2:[b] if b>=0 else []}


@lru_cache(maxsize=40000)
def output(k,a,b):
    m=detector(k)
    x=stimulus(a,b)
    _,levels=from_prediction(voltage(m["paths"],x),m["theta"])
    return tuple(np.flatnonzero(np.diff(levels,prepend=0)>0).tolist())


@lru_cache(maxsize=4096)
def packet(a,b):
    return tuple(sorted((tick,k-LO) for k in SLOTS for tick in output(k,a,b)))


def delivered(pulses,trigger):
    # Only events available at trigger. One and only one open contact.
    live=[slot for tick,slot in pulses if tick<=trigger]
    return live[0] if len(live)==1 else -1


def held(a,b,trigger,reset=-1):
    tap=reg.capture(a,b,reset,trigger)
    return tap-LO if LO<=tap<=HI else -1
