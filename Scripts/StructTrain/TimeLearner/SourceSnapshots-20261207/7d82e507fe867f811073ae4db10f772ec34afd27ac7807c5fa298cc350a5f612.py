from pathlib import Path
import ctypes as C,json,datetime
class NETRESOURCE(C.Structure):
 _fields_=[('dwScope',C.c_ulong),('dwType',C.c_ulong),('dwDisplayType',C.c_ulong),('dwUsage',C.c_ulong),('lpLocalName',C.c_wchar_p),('lpRemoteName',C.c_wchar_p),('lpComment',C.c_wchar_p),('lpProvider',C.c_wchar_p)]
remote='\\\\10.245.1.12\\Nmsdk-StructTrainExpArchive';resource=NETRESOURCE();resource.dwType=1;resource.lpRemoteName=remote
mpr=C.WinDLL('mpr',use_last_error=True);mpr.WNetAddConnection2W.argtypes=[C.POINTER(NETRESOURCE),C.c_wchar_p,C.c_wchar_p,C.c_ulong];mpr.WNetAddConnection2W.restype=C.c_ulong
result=mpr.WNetAddConnection2W(C.byref(resource),None,'M40\\user',0);r=dict(observed_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),connection_result=result,existing_connections_cancelled=False,credentials_read_or_reported=False)
if result==0:
 try:r['archive_marker']=json.loads((Path(remote)/'archive.root.json').read_bytes())
 except Exception as e:r['marker_error']=str(e)
print(json.dumps(r))
