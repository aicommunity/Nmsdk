"""Assemble the private, pinned Ubuntu x86-64 tools for the C++ lesson. Never install on the host."""
import argparse
import gzip
import hashlib
import itertools
import json
import tarfile
from pathlib import Path


GC = 'lib/gcc/x86_64-linux-gnu/11/'
LIB = 'lib/x86_64-linux-gnu/'
BINS = 'c++ as ld nm readelf make ar ranlib sh'
COMPILER = '''cc1plus collect2 liblto_plugin.so lto-wrapper crtbeginS.o crtbegin.o crtend.o crtendS.o
              libgcc.a libgcc_s.so libstdc++.so'''
SYSTEM = '''Scrt1.o crt1.o crti.o crtn.o libgcc_s.so.1 libstdc++.so.6 libc.so.6 libc.so libc_nonshared.a
            libm.so libm.so.6 libmvec.so.1 libdl.so.2 libdl.a libpthread.so.0 libpthread.a librt.so.1 librt.a
            libz.so.1 libzstd.so.1 libgmp.so.10 libisl.so.23 libmpc.so.3 libmpfr.so.6 libbfd-2.38-system.so
            libctf-nobfd.so.0 libctf.so.0 libopcodes-2.38-system.so ld-linux-x86-64.so.2
            liblzma.so.5 libgnutls.so.30 libp11-kit.so.0 libffi.so.8 libidn2.so.0 libunistring.so.2
            libtasn1.so.6 libnettle.so.8 libhogweed.so.6 libglib-2.0.so.0 libpcre.so.3 libfreetype.so.6
            libpng16.so.16 libbrotlidec.so.1 libbrotlicommon.so.1 libexpat.so.1 libuuid.so.1 libssh.so.4
            libgssapi_krb5.so.2 libkrb5.so.3 libk5crypto.so.3 libkrb5support.so.0 libcom_err.so.2
            libkeyutils.so.1 libresolv.so.2 libbsd.so.0 libmd.so.0 libudev.so.1 libdbus-1.so.3
            libsystemd.so.0 liblz4.so.1 libcap.so.2 libgcrypt.so.20 libgpg-error.so.0'''
CMAKE_FILES = '0d508289fc415b83d8f60f735cafbaccd9a712d4cead9b308646ef5e135ba0ed'


def require(ok, label):
    if not ok:
        raise ValueError(f'Unsupported tool input: {label}')


def sha(data):
    return hashlib.sha256(data).hexdigest()


def members(cmake, profile):
    headers = profile['headers']
    require(len(headers) == profile['systemCount'] == 369, 'headers')
    pins = profile['tools']['tools']
    checks = {'bin/c++': pins['gcc'], 'bin/ld': pins['ld'], GC+'libgcc.a': pins['libgcc.a'],
              GC+'libstdc++.so': pins['libstdc++.so'], **headers}
    files = dict.fromkeys(headers, False)
    for folder, items, executable in [('bin/', BINS, True), (GC, COMPILER, True), (LIB, SYSTEM, False)]:
        for name in items.split():
            files[folder+name] = (executable and '.' not in name) or name == 'ld-linux-x86-64.so.2'
    for name in sorted(files):
        require(not Path(name).is_absolute() and '..' not in Path(name).parts, name)
        file = Path('/usr') / name
        require(file.resolve(strict=True).is_relative_to('/usr'), name)
        data = file.read_bytes()
        if name in checks:
            require(sha(data) == checks[name], name)
        yield 'usr/'+name, data, files[name]
    roster = []
    modules = cmake/'share/cmake-3.28/Modules'
    for name in ['bin/cmake', 'bin/ctest', *sorted(p.relative_to(cmake).as_posix()
                                                  for p in modules.rglob('*') if p.is_file())]:
        data = (cmake / name).read_bytes()
        roster.append(f'{sha(data)}  {name}\n')
        yield 'usr/'+name, data, name.startswith('bin/')
    require(sha(''.join(roster).encode()) == CMAKE_FILES, 'CMake 3.28.4')
    yield 'host/bwrap', Path('/usr/bin/bwrap').read_bytes(), True
    yield 'host/libcap.so.2', (Path('/usr')/LIB/'libcap.so.2').read_bytes(), False


def stage(parts, root):
    root.mkdir(mode=0o700)
    lines = []
    for key, data, executable in parts:
        name = Path(key)
        require(not name.is_absolute() and len(name.parts) > 1 and '..' not in name.parts
                and name.parts[0] in ('usr', 'host') and str(name.as_posix()) == key
                and not any(c in key for c in '\\' + '\r\n'), key)
        dest = root/name
        dest.parent.mkdir(parents=True, exist_ok=True)
        with dest.open('xb') as f:
            f.write(data)
        dest.chmod(0o555 if executable else 0o444)
        lines.append(f'{sha(data)}  {key}\n')
    catalogue = ''.join(sorted(lines, key=lambda row: row[66:])).encode()
    return catalogue


def runtime(table):
    data = json.loads(table.read_bytes())['libraries']
    require(len(data) == 24, 'Ubuntu Base libraries')
    lines = []
    for key, entry in sorted(data.items()):
        require(key.startswith('lib') and Path(key).name == key and
                all(x.isascii() and (x.isalnum() or x in '._+-') for x in key), key)
        lines.append(f"{entry['sha256']}  lib/{key}\n")
    lines.append('bd181a986ce3398087b5569c294dfc75db9b7df941b9036050a0316dcc9cf21d  fonts.conf\n')
    lines.append('e7dd2c5bd3bc20d38d0bd136e891fe8afa7bd02172a01b6b8b821bd3da1604fe  THIRD-PARTY-NOTICES.txt\n')
    return ''.join(lines).encode()


def archive(root):
    path = root.with_name(root.name+'.tar.gz')
    with path.open('xb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as zipped:
        with tarfile.open(fileobj=zipped, mode='w|') as bundle:
            top = tarfile.TarInfo('DeveloperTools')
            top.type = tarfile.DIRTYPE
            top.mode = 0o555
            bundle.addfile(top)
            for file in sorted(root.rglob('*')):
                info = tarfile.TarInfo('DeveloperTools/'+file.relative_to(root).as_posix())
                if file.is_dir():
                    info.type = tarfile.DIRTYPE
                    info.mode = 0o555
                    bundle.addfile(info)
                else:
                    info.mode = file.stat().st_mode & 0o555
                    info.size = file.stat().st_size
                    with file.open('rb') as stream:
                        bundle.addfile(info, stream)
    print(path, sha(path.read_bytes()))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--cmake', required=True, type=Path)
    parser.add_argument('--output', required=True, type=Path)
    parser.add_argument('--local-test', required=True, action='store_true')
    args = parser.parse_args()
    require(not args.output.exists() and not args.output.with_name(args.output.name+'.tar.gz').exists(),
            'new destination required')
    here = Path(__file__).parent
    profile = json.loads((here / 'Toolchain07.json').read_bytes())
    extras = [('host/runtime.sha256', runtime(here.parents[1]/'LinuxFull/Base19.json'), False),
              ('host/RunDeveloper', (here/'RunDeveloper').read_bytes().replace(b'\r\n', b'\n'), True)]
    parts = members(args.cmake.resolve(strict=True), profile)
    catalogue = stage(itertools.chain(parts, extras), args.output)
    count = len(catalogue.splitlines())
    print(sha(catalogue), count, flush=True)
    require(sha(catalogue) == '79b81ccee3fa6a08926fe46db35d2f1ef5f1d5e078a3fc625efbb1d846cea146', 'catalogue')
    (args.output/'tools.sha256').write_bytes(catalogue)
    script = (here/'BuildDeveloper.in').read_text(encoding='utf-8')
    script = script.replace('@TOOLS@', sha(catalogue)).replace('@COUNT@', str(count))
    wrapper = args.output/'BuildDeveloper'
    wrapper.write_text(script, encoding='utf-8', newline='\n')
    wrapper.chmod(0o555)
    archive(args.output)


if __name__ == '__main__':
    main()
