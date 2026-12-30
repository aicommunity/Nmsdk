"""Only narrow local inputs cross this interface into PulseLib."""
import ctypes as C
from pathlib import Path

dll = C.CDLL(str(Path(__file__).with_name("signals.so").resolve()))
I, Ptr = C.c_int, C.c_void_p
V = C.POINTER(I)
for name, ret, args in (
    ("change", I, [V,I,V,I,I,V]), ("begin_local", Ptr, [I]), ("current", I, [Ptr]),
    ("observe", I, [Ptr,I,I,I]), ("release_local", None, [Ptr]),
    ("protect", I, [I,V,I,V,I,I])):
    fn = getattr(dll, name)
    fn.restype, fn.argtypes = ret, args


def vector(seq):
    return (I*len(seq))(*seq)


def change(longer, shorter, discharge=-1):
    out = (I*3)()
    vote = dll.change(vector(longer), len(longer), vector(shorter), len(shorter), discharge, out)
    assert vote in (0,1)
    return dict(vote=bool(vote), tick=out[0], drift=out[1], measured=bool(out[2]))


def protect(mode, extra, peer=(), discharge=-1):
    value = dll.protect(mode, vector(extra), len(extra), vector(peer), len(peer), discharge)
    assert value in (0,1)
    return bool(value)


def grow(mode, signal):
    p = dll.begin_local(mode)
    assert p
    history = []
    try:
        for i in range(20):
            d = dll.current(p)
            a, b = signal(d)
            result = dll.observe(p, mode, a, b)
            assert result in (0,1,2)
            history.append((d, a, b))
            if result:
                return d if result == 1 else None, history
        raise RuntimeError("limit failure")
    finally:
        dll.release_local(p)
