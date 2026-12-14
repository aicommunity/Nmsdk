"""Run in the staging folder after Actual Installer Free 5.6. Use a fresh directory."""
from pathlib import Path
import zlib,struct,subprocess
b=Path('NeuroModelerQt-1.2.3.0.exe').read_bytes()
if not __debug__: raise RuntimeError("Run without -O")
if Path("info").exists(): raise FileExistsError("info")
Path("verified").mkdir()
Path("meta.cab").write_bytes(b[b.rfind(b'MSCF'):])
subprocess.run([r"C:\Program Files (x86)\Actual Installer\Data\7za.exe","x","meta.cab","-oinfo","-aos"],check=True)
p=b.find(b'MSCF')
text=Path('info/aisetup.ini').read_text(encoding='mbcs')
assert 'AppVersion=1.2.3.0' in text
seen=set()
for line in text.split('[Files]\n')[1].splitlines():
    if not line:break
    path,n,*rest=line.split('=',1)[1].split('?')
    if not int(n):
        assert path==r'<InstallDir>\Uninstall.exe'
        break
    assert path.startswith('<InstallDir>\\Bin\\') and '..' not in path and ':' not in path and not path.startswith('<InstallDir>\\\\')
    rel=Path(path.split('\\',1)[1])
    assert rel not in seen
    seen.add(rel)
    cab=b[p:p+int(n)]
    p+=int(n)
    assert cab[:4]==b'MSCF' and int.from_bytes(cab[8:12],'little')==len(cab)
    offset,blocks,kind=struct.unpack_from('<IHH',cab,36)
    data=b''
    for i in range(blocks):
        size,raw=struct.unpack_from('<HH',cab,offset+4)
        buf=cab[offset+8:offset+8+size]
        offset+=8+size
        assert kind==1 and buf[:2]==b'CK'
        decoded=zlib.decompressobj(-15,zdict=data[-32768:]).decompress(buf[2:])
        assert len(decoded)==raw
        data+=decoded
    assert data==(Path('InstallSourcesQt')/rel).read_bytes(),rel
    target=Path('verified')/rel
    target.parent.mkdir(parents=True,exist_ok=True)
    target.write_bytes(data)
assert p==b.rfind(b'MSCF')
assert seen=={f.relative_to('InstallSourcesQt') for f in Path('InstallSourcesQt').rglob('*') if f.is_file()}
print(len(seen))
