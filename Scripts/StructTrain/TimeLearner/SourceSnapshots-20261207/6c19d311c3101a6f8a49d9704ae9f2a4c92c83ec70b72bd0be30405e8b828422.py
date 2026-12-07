from pathlib import Path
import ctypes as C,json,xml.etree.ElementTree as ET
crt=C.CDLL('ucrtbase');crt.atoi.argtypes=[C.c_char_p];crt.atoi.restype=C.c_int
crt.strtoull.argtypes=[C.c_char_p,C.c_void_p,C.c_int];crt.strtoull.restype=C.c_ulonglong
tokens=(b'4294967295',b'9223372036854775807',b'18446744073709551615')
values=[dict(token=x.decode(),old_atoi=crt.atoi(x),old_as_unsigned=C.c_uint(crt.atoi(x)).value,full_unsigned=crt.strtoull(x,None,10)) for x in tokens]
b=Path('C:/Projects/TimeLearnerWorker/jobs/windows-terminal-physical-data8-native78-a1/native-gate')
preconditions={p.relative_to(b).as_posix():json.loads(p.read_bytes()) for p in b.rglob('*terminal_selection_precondition.json') if 'Classic_2000_N0_terminal_restore_4_' in p.name}
times={node.attrib.get('classname','')+'.'+node.attrib.get('name',''):node.attrib.get('time') for node in ET.fromstring((b/'native.xml').read_bytes()).iter('testcase') if node.attrib.get('name')=='ClassicFailedAttachmentRetainsOriginalModel'}
print(json.dumps(dict(decimal_conversion=values,attach_rollback_preconditions=preconditions,junit_times=times)))
