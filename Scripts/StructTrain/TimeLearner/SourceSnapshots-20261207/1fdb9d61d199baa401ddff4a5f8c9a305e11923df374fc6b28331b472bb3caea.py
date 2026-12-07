from tl_remote_api_20261130 import *
import concurrent.futures
s='import json,sys,importlib.util\nprint(json.dumps(dict(python=sys.version,matplotlib=str(importlib.util.find_spec("matplotlib")))))'
with concurrent.futures.ThreadPoolExecutor(max_workers=2)as e:
 fs={e.submit(remote,'Windows-matplotlib-readiness-'+ip,ip,s,py=py):ip for ip,py in [('8','C:/Python313/python.exe'),('14','C:/Users/User/AppData/Local/Python/pythoncore-3.14-64/python.exe')]}
 for f in concurrent.futures.as_completed(fs):
  try:print(fs[f],f.result())
  except BaseException as ex:print(fs[f],str(ex))
