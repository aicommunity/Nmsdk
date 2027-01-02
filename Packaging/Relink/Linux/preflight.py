"""Check the Linux Developer 0.0.0.7 build host without transferring a kit or running a binary."""
import argparse
from contextlib import contextmanager, redirect_stdout
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
COMMON = 'e778f71bcbb5fe9a0e8eee8655aa1f8b4cf8f81c472782523d7487ada1da47e2'
PIN = 'b4d3f2e01ab4c108e041cc7f6f45b537e6fcf702d8b227aa240f9ea0f8a05eaf'
USR = Path('/usr')
helper = HERE / 'relink_common.py'
if helper.resolve() != helper or hashlib.sha256(helper.read_bytes().replace(b'\r\n', b'\n')).hexdigest() != COMMON:
    sys.exit('Проверьте контрольную сумму relink_common.py.')
sys.path.insert(0, str(HERE))
from relink_common import (CXX, abi, abi_headers, canonical, capture, check, depfiles, digest, elf,
                           ensure_new, get, put, regular, run, safe, sha)


def read_profile(file, pin):
    check(pin == PIN and sha(regular(file)) == PIN, 'Неверная контрольная сумма Toolchain07.json.')
    spec = get(file)
    table = spec['headers']
    expected = [[str(USR / safe(k)), v] for k, v in table.items()]
    check(spec['schema'] == 1 and spec['target'] == 'linux-x64-qt6' and spec['version'] == '0.0.0.7'
          and len(table) == spec['systemCount'] == 369
          and all(k.startswith(('include/', 'lib/gcc/')) for k in table)
          and digest(canonical(sorted(expected, key=lambda x: Path(x[0])))) == spec['systemHeaders'],
          'Неверная ведомость системных заголовков.')
    return spec


@contextmanager
def isolated(temp):
    # Reject the same settings as relink.py, then remove other inherited search paths.
    blocked = ('LD_PRELOAD', 'LD_LIBRARY_PATH', 'LIBRARY_PATH', 'CPATH', 'CPLUS_INCLUDE_PATH',
               'GCC_EXEC_PREFIX', 'COMPILER_PATH', 'DEPENDENCIES_OUTPUT', 'C_INCLUDE_PATH',
               'LD_AUDIT', 'SUNPRO_DEPENDENCIES', 'GCC_COMPARE_DEBUG', 'GCC_SPECS')
    check(not any(os.environ.get(k) for k in blocked), 'Заданы внешние пути. Используйте env -i.')
    old = os.environ.copy()
    try:
        os.environ.clear()
        os.environ.update(PATH='/usr/bin:/bin', LC_ALL='C.UTF-8')
        if temp:
            os.environ['TMPDIR'] = str(temp)
        yield
    finally:
        os.environ.clear()
        os.environ.update(old)


def compare(expected, observed, prefix=''):
    changes = []
    for key in expected.keys() | observed.keys():
        if isinstance(expected.get(key), dict) and isinstance(observed.get(key), dict):
            changes.extend(compare(expected[key], observed[key], prefix + key + '.'))
        elif key not in observed or key not in expected or observed[key] != expected[key]:
            changes.append(prefix + key)
    return sorted(changes)


def check_headers(spec):
    changed, available = [], set()
    for name, pin in spec['headers'].items():
        try:
            path = regular(USR / safe(name))
            if sha(path) == pin:
                available.add(path)
                continue
        except (OSError, RuntimeError):
            pass
        changed.append(name)
    combined = None
    if not changed:
        combined, count = abi_headers(available)
        check((combined, count) == (spec['systemHeaders'], spec['systemCount']),
              'Набор заголовков изменился во время проверки.')
    return dict(count=len(available), expectedCount=spec['systemCount'], sha256=combined,
                expectedSha256=spec['systemHeaders'], changed=changed)


def compile_sample(work, spec):
    # Only the two public standard-library types can be measured without the actual kit.
    src, obj, deps, out = (work / ('sample.' + suffix) for suffix in ('cpp', 'o', 'd', 'elf'))
    src.write_text("""#include <gflags/gflags.h>
#include <glog/logging.h>
#include <string>
#include <span>
#include <vector>
namespace RDK { class ULibrary; }
static_assert(__cplusplus >= 202002L && sizeof(void*) == 8);
extern "C" {
    char nm_string_sizeof[sizeof(std::string)];
    char nm_string_alignof[alignof(std::string)];
    char nm_vector_sizeof[sizeof(std::vector<RDK::ULibrary*>)];
    char nm_vector_alignof[alignof(std::vector<RDK::ULibrary*>)];
}
int main(int argc, char** argv) {
    std::span<char*> args(argv, argc);
    return args.empty() || std::string(args.front()).empty();
}
""", encoding='ascii')
    with redirect_stdout(sys.stderr):
        comp = run([CXX, '-std=gnu++20', '-O3', '-DNDEBUG', '-fPIC', '-MD', '-MF', deps,
                    '-c', src, '-o', obj], work / 'compile.log', work)
    used = depfiles(deps)
    check(src in used and all(p == src or p.is_relative_to(USR) for p in used), 'Нештатный путь заголовка.')
    required = {'gflags/gflags.h', 'glog/logging.h'}
    check({USR / 'include' / k for k in required} <= used, 'Не подтверждены заголовки glog и gflags.')
    nm = capture('/usr/bin/nm', '-S', '--defined-only', str(obj))
    types = {'string': 'std::string', 'vector': 'std::vector<RDK::ULibrary*>'}
    measured = {}
    for value, key, op in re.findall(r'^[a-f0-9]+ ([a-f0-9]+) B nm_(string|vector)_(sizeof|alignof)$', nm, re.M):
        measured.setdefault(types[key], {})[op] = int(value, 16)
    check(measured == spec['standardTypes'], 'Размер или выравнивание типов C++ не совпадают.')
    with redirect_stdout(sys.stderr):
        linked = run([CXX, '-Wl,-z,defs', obj, '-o', out], work / 'link.log', work)
    info = elf(out)
    check(not info['runpath'], 'Обнаружен неожиданный путь поиска библиотек.')
    return dict(compile=comp, link=linked, includes=len(used) - 1, standardTypes=measured,
                glogAndGflagsHeaders=True, sourceSha256=sha(src), binarySha256=sha(out), elf=info)


def preflight(spec, out):
    if out:
        check(not out.resolve().is_relative_to(HERE), 'Для проверки нужна новая отдельная папка.')
        ensure_new(out)
    result = dict(version=spec['version'], target=spec['target'], profile=PIN, manifest=spec['manifest'],
                  localTestOnly=True, productExecuted=False, probeExecuted=False, probe=None,
                  status='refused', issues=[])
    try:
        with isolated(ensure_new(out / 'tmp') if out else None):
            result['tools'] = abi()
            result['toolDifferences'] = compare(spec['tools'], result['tools'])
            result['headers'] = check_headers(spec)
            if result['toolDifferences']:
                result['issues'].append('Версия инструментов или двоичный интерфейс отличаются.')
            if result['headers']['changed']:
                result['issues'].append('Не найдены или изменены системные заголовки.')
            if not result['issues']:
                if out:
                    result['probe'] = compile_sample(out, spec)
                result['status'] = 'compiled-x64' if out else 'fingerprints-only'
    except RuntimeError as error:
        result['issues'].append(str(error))
    except (OSError, AttributeError, subprocess.SubprocessError) as error:
        result['issues'].append('Проверьте установленные средства сборки и журналы. ' + type(error).__name__)
    if out:
        put(out / 'report.json', result)
    return result


def main():
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument('--local-test', action='store_true', required=True)
    parser.add_argument('--sha256', required=True, help='Проверенная сумма Toolchain07.json')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--inspect-only', action='store_true', help='Только проверка файлов и препроцессора')
    mode.add_argument('--out', type=Path, help='Новая папка для компиляции и отчёта')
    args = parser.parse_args()
    check(sys.platform == 'linux' and sys.version_info >= (3, 10) and sys.flags.isolated and sys.dont_write_bytecode,
          'Нужны Linux и Python 3.10+ с -I -B.')
    result = preflight(read_profile(HERE / 'Toolchain07.json', args.sha256), args.out)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if result['status'] == 'refused':
        sys.exit(1)


if __name__ == '__main__':
    try:
        main()
    except (OSError, RuntimeError) as error:
        sys.exit('Отказ. ' + str(error))
