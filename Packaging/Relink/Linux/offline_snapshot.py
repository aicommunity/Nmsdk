"""Rebind the checked Linux tools archive to the new Developer component without modifying the old kit."""
import argparse
import gzip
import json
from io import BytesIO
from pathlib import Path
import re
import sys
import tarfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from layout import digest, document, object_pairs, ordinary, require, write_new
sys.path.pop(0)

TOOLS = '1feca2901e7de2fe42d9a5c3e7f8c3d0006dd8723bbdb422a19cfcf38e44e507'
DEVELOPER = 'be72fe952446fa51a89b4d49dceb086c9be4b75c3a8bac39e5e470486732cd51'
ENTRY = 'DeveloperTools/BuildDeveloper'
WRAPPER = '7de98e3fdac63f909645dc659709ff16490b31775bfbdf63b241244041a847d8'
DEVELOPER24 = 'c7ee0ce3b1c9f8a7621c6ad1a1707845296b77f27afe253db29e3af2f6c41b7a'
WRAPPER24 = 'da53db14e24bf622b134ecf1da8fd5fc34d9a99efc73f9b48f893ae399414551'
WRAPPERS = {DEVELOPER: WRAPPER, DEVELOPER24: WRAPPER24}
FILES = {'Rebuild/Build.cmake', 'Rebuild/Platform.cmake', 'PulseExample/CMakeLists.txt',
         'PulseExample/tests/Shape.cpp', 'PulseExample/PulseShape.h'}


def rebind(wrapper, files, runtime):
    rows = {name: pin for pin, name in (line.split('  ') for line in runtime.splitlines())}
    require(len(rows) == 26 and {n for n in rows if not n.startswith('lib/')} ==
            {'fonts.conf', 'THIRD-PARTY-NOTICES.txt'}, 'Wrong runtime')
    for name, pin in rows.items():
        require(files['Bin/Platform/Developer-Linux/' + name]['sha256'] == pin, 'Wrong runtime input: ' + name)
    bindings = re.findall(r'^([0-9a-f]{64})  (\S+)$', wrapper, re.M)
    require(len(bindings) == len(FILES) and {n for _, n in bindings} == FILES, 'Wrong wrapper bindings')
    for pin, name in bindings:
        require(wrapper.count(pin) == 1, 'Ambiguous pin')
        wrapper = wrapper.replace(pin, files['Developer/' + name]['sha256'])
    # Build.cmake has already copied all 97 shared libraries. Verify the 24 runtime entries
    # in place and keep the original post-copy sha256sum check over all 26 inputs.
    first, end = '    [[ -f $runtime/$name', '  done < "$here/host/runtime.sha256"'
    require(wrapper.count(first) == wrapper.count(end) == 1, 'Wrong copy loop')
    copy = '''    dst=$out/Build/bin/$name
    [[ -f $runtime/$name && ! -L $runtime/$name && ! -L $dst ]] || fail "Неожиданный файл $name"
    if [[ $name == lib/* ]]; then
      [[ -f $dst ]]
    else
      [[ ! -e $dst ]]
      cp -- "$runtime/$name" "$dst"
    fi
'''
    return (wrapper[:wrapper.index(first)] + copy + wrapper[wrapper.index(end):]).encode()


def compose(source, index, output):
    ordinary(source)
    ordinary(index)
    index_data = index.read_bytes()
    developer = digest(index_data)
    require(developer in WRAPPERS, 'Wrong tools or Developer')
    wrapper = WRAPPERS[developer]
    source_data = source.read_bytes()
    require(digest(source_data) == TOOLS, 'Wrong tools or Developer')
    raw = gzip.decompress(source_data)
    with tarfile.open(fileobj=BytesIO(raw), mode='r:') as tar:
        item = tar.getmember(ENTRY)
        original = tar.extractfile(item).read().decode()
        runtime = tar.extractfile('DeveloperTools/host/runtime.sha256').read().decode()
        checked = json.loads(index_data, object_pairs_hook=object_pairs,
                             parse_constant=lambda x: require(False, 'Invalid number'))
        new = rebind(original, checked['files'], runtime)
        require(digest(new) == wrapper, 'Unexpected new launcher')
        base, offset = item.offset, item.offset_data
        require(offset == base + 512 and raw[base:offset] == item.tobuf(), 'Different tar header')
        end = offset + ((item.size + 511) // 512) * 512
        require((len(new) + 511) // 512 == (end - offset) // 512, 'Changed tar allocation')
        item.size = len(new)
        data = raw[:base] + item.tobuf() + new.ljust(end - offset, b'\0') + raw[end:]
    archive = gzip.compress(data, compresslevel=9, mtime=0)
    with tarfile.open(fileobj=BytesIO(archive), mode='r:gz') as tar:
        require(tar.extractfile(ENTRY).read() == new, 'Changed launcher')
    write_new(output, archive)
    return dict(localTest=True, releaseAuthorized=False, developer=developer, source=TOOLS, wrapper=wrapper,
                archive=digest(archive), size=len(archive))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('source', 'index', 'output'):
        cli.add_argument('--' + name, type=Path, required=True)
    print(document(compose(**vars(cli.parse_args()))).decode(), end='')
