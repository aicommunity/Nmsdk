import ctypes as C,json
class Memory(C.Structure):
    _fields_=[('length',C.c_ulong),('load',C.c_ulong),('physical_total',C.c_ulonglong),('physical_available',C.c_ulonglong),('pagefile_total',C.c_ulonglong),('pagefile_available',C.c_ulonglong),('virtual_total',C.c_ulonglong),('virtual_available',C.c_ulonglong),('extended_available',C.c_ulonglong)]
m=Memory();m.length=C.sizeof(m)
assert C.WinDLL('kernel32',use_last_error=True).GlobalMemoryStatusEx(C.byref(m))
print(json.dumps({'physical_total_bytes':m.physical_total,'physical_available_bytes':m.physical_available,'pagefile_available_bytes':m.pagefile_available,'purpose':'bounded worker memory admission only'}))
