import ctypes as C,json
from ctypes import wintypes as W
class Memory(C.Structure):
 _fields_=[('length',W.DWORD),('load',W.DWORD),('total_physical',C.c_ulonglong),('available_physical',C.c_ulonglong),('total_pagefile',C.c_ulonglong),('available_pagefile',C.c_ulonglong),('total_virtual',C.c_ulonglong),('available_virtual',C.c_ulonglong),('available_extended_virtual',C.c_ulonglong)]
m=Memory();m.length=C.sizeof(m);assert C.windll.kernel32.GlobalMemoryStatusEx(C.byref(m));print(json.dumps(dict(total_physical=m.total_physical,available_physical=m.available_physical,available_commit=m.available_pagefile,memory_load_percent=m.load)))
