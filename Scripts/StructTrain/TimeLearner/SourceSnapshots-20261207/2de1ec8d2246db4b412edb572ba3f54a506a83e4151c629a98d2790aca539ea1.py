from pathlib import Path, PurePosixPath
import hashlib, io, json, os, runpy, stat, sys, urllib.parse, urllib.request, zipfile
c=Path(sys.argv[1]);b=Path('C:/Projects/TimeLearnerWorker')
request=json.loads((c/'request.json').read_bytes())
target=b/request['dependency_target'];assert not target.exists()
def fetch(url,limit):
    parsed=urllib.parse.urlsplit(url)
    assert parsed.scheme=='https' and parsed.hostname in ('pypi.org','files.pythonhosted.org')
    assert not parsed.username and not parsed.password
    with urllib.request.urlopen(url,timeout=40) as response:
        assert urllib.parse.urlsplit(response.url).hostname in ('pypi.org','files.pythonhosted.org')
        raw=response.read(limit+1);assert len(raw)<=limit
        return raw
metadata_raw=fetch('https://pypi.org/pypi/pip/json',4*1024**2)
metadata=json.loads(metadata_raw)
wheels=[item for item in metadata['urls'] if item['packagetype']=='bdist_wheel'
        and item['filename'].endswith('-py3-none-any.whl')]
assert len(wheels)==1
wheel=wheels[0];assert 0<wheel['size']<=16*1024**2
raw=fetch(wheel['url'],16*1024**2)
assert len(raw)==wheel['size'] and hashlib.sha256(raw).hexdigest()==wheel['digests']['sha256']
(c/'pip-bootstrap.whl').write_bytes(raw)
bootstrap=c/'pip-bootstrap';assert not bootstrap.exists();bootstrap.mkdir()
with zipfile.ZipFile(io.BytesIO(raw)) as archive:
    assert sum(info.file_size for info in archive.infolist())<=64*1024**2
    for info in archive.infolist():
        relative=PurePosixPath(info.filename)
        assert not relative.is_absolute() and '..' not in relative.parts
        assert '\\' not in info.filename and ':' not in info.filename
        assert relative.parts[0]=='pip' or relative.parts[0].endswith('.dist-info')
        assert stat.S_IFMT(info.external_attr>>16)!=stat.S_IFLNK
        path=bootstrap/Path(*relative.parts)
        assert path.resolve().is_relative_to(bootstrap.resolve())
        if info.is_dir():path.mkdir(parents=True,exist_ok=True)
        else:path.parent.mkdir(parents=True,exist_ok=True);path.write_bytes(archive.read(info))
pin=dict(kind='timelearner_isolated_pip_bootstrap',schema_version=1,
         version=metadata['info']['version'],url=wheel['url'],sha256=wheel['digests']['sha256'],
         bytes=len(raw),metadata_sha256=hashlib.sha256(metadata_raw).hexdigest(),
         base_python_environment_modified=False)
(c/'pip-bootstrap-pin.json').write_bytes((json.dumps(pin,indent=2)+'\n').encode())
sys.path.insert(0,str(bootstrap));sys.dont_write_bytecode=True
sys.argv=['pip','install','--target',str(target),'--only-binary=:all:',
          '--index-url',request['package_index'],'--report',str(c/'pip-report.json'),
          '--disable-pip-version-check','--no-cache-dir','--no-compile',*request['packages']]
runpy.run_module('pip',run_name='__main__')
