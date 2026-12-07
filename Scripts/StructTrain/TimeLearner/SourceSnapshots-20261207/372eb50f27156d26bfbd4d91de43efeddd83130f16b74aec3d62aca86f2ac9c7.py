import ctypes,json
class Memory(ctypes.Structure):
 _fields_=[('length',ctypes.c_ulong),('load',ctypes.c_ulong)]+[(x,ctypes.c_ulonglong) for x in ('total_physical','available_physical','total_page','available_page','total_virtual','available_virtual','extended')]
m=Memory();m.length=ctypes.sizeof(m);assert ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m));print(json.dumps(dict(total_physical_bytes=m.total_physical,available_physical_bytes=m.available_physical,load_percent=m.load)))
