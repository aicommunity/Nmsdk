"""Windows x64 Developer 0.0.0.9. Check installed build tools before transferring the kit."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import runpy
import struct
import subprocess
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
KIT_LF = '1e4add5f57646441f69703ba67ddd6e2f871ea30506428040b12e33717ba2f28'
SAMPLE = b"""#include <algorithm>
#include <filesystem>
#include <span>
#include <vector>
#include <Windows.h>
static_assert(_MSVC_LANG >= 202002L && sizeof(void*) == 8);
int main() {
    std::vector<unsigned> v{2, 1, 3};
    std::ranges::sort(std::span<unsigned>(v));
    const std::filesystem::path p(L"sample.cpp");
    return v.front() == 1 && p.has_extension() && GetCurrentProcessId() ? 0 : 1;
}
"""


def need(ok, message):
    if not ok:
        raise ValueError(message)


def checked_inputs(here, approved):
    # This file is the only new entry point. Use the existing checks before loading rebuild.py.
    source = here / 'kit.py'
    need(hashlib.sha256(source.read_bytes().replace(b'\r\n', b'\n')).hexdigest() == KIT_LF,
         'Проверьте контрольную сумму kit.py.')
    kit = SimpleNamespace(**runpy.run_path(str(source), run_name='_kit'))
    kit.local(here)
    for name in ('kit.py', 'recipe.json', 'rebuild.py'):
        kit.local(here / name)
    recipe = kit.check_inputs(approved, here)
    driver = SimpleNamespace(**runpy.run_path(str(here / 'rebuild.py'), run_name='_rebuild'))
    return kit, driver, recipe


def inventory(args, recipe, driver):
    """Report all mismatches together. The original toolchain() makes the final decision."""
    roots = {'vc': args.vc, 'sdk': args.sdk}
    sdk = recipe['sdk']
    bins = ['vc/bin/Hostx64/x64', f'sdk/bin/{sdk}/x64']
    headers = ['vc/include'] + [f'sdk/Include/{sdk}/{n}' for n in ('ucrt', 'um', 'shared', 'winrt', 'cppwinrt')]
    libs = ['vc/lib/x64', f'sdk/Lib/{sdk}/um/x64', f'sdk/Lib/{sdk}/ucrt/x64']

    def path(name):
        top, rest = name.split('/', 1)
        return roots[top] / rest

    folders = {d: path(d).is_dir() for d in bins + headers + libs}
    issues = ['Нет каталога ' + d for d, ok in folders.items() if not ok]
    measured = {}
    for group in ('tools', 'system'):
        measured[group] = {}
        for file, pin in recipe[group].items():
            parts = libs if group == 'system' else [bins[0 if file in ('cl.exe', 'link.exe') else 1]]
            candidates = [p + '/' + file for p in parts if (path(p) / file).is_file()]
            item = dict(expected=pin, found=candidates, actual=None)
            if len(candidates) != 1:
                reason = 'Не найден файл ' if not candidates else 'Несколько файлов с именем '
                issues.append(reason + file)
            else:
                try:
                    item['actual'] = driver.sha(path(candidates[0]))
                    if item['actual'] != pin:
                        issues.append('Не совпадает SHA-256 ' + candidates[0])
                except OSError:
                    issues.append('Не удалось прочитать ' + candidates[0])
            measured[group][file] = item
    return dict(**measured, folders=folders, issues=issues,
                headerDirectories=sum(folders[h] for h in headers),
                matched={k: sum(i['actual'] == i['expected'] for i in v.values()) for k, v in measured.items()})


def probe(work, recipe, driver, tools):
    binary, headers, libraries, system, env = tools
    temp = work / 'tmp'
    temp.mkdir()
    # The transferred kit is absent. Do not search the script directory for libraries.
    env.update(TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp), LIB=os.pathsep.join(map(str, libraries)))
    source, obj, exe = (work / ('sample.' + suffix) for suffix in ('cpp', 'obj', 'exe'))
    deps, refs = work / 'headers.json', work / 'resolved.rsp'
    source.write_bytes(SAMPLE)
    spec = recipe['targets']['NeuroModelerConsole']
    q = driver.q
    flags = ['/nologo', '/TP', '/c', *spec['flags'], '/Fo' + q(obj), '/sourceDependencies', q(deps), q(source)]
    comp = driver.run(binary / 'cl.exe', work, [' '.join(flags)], env)
    data = json.loads(deps.read_text('utf-8-sig'))['Data']
    used = {Path(p).resolve() for p in data['Includes']}
    need(Path(data['Source']).resolve() == source and all(any(p.is_relative_to(h) for h in headers) for p in used),
         'Обнаружен заголовок за пределами проверяемой среды.')
    need({'vector', 'span', 'filesystem', 'algorithm', 'windows.h'} <= {p.name.lower() for p in used},
         'Нет ожидаемых заголовков C++20 или Windows SDK.')
    inputs = [obj, *system.values()]
    flags = ['/nologo', *spec['link'], '/MANIFEST:EMBED', '/VERBOSE:LIB', '/OUT:' + q(exe),
             '/LINKREPROFULLPATHRSP:' + q(refs)]
    link = driver.run(binary / 'link.exe', work, flags + list(map(q, inputs)), env)
    paths = [Path(row.strip('"')) for row in refs.read_text('utf-16').splitlines() if row]
    need(paths == inputs, 'Компоновщик получил другие входные файлы.')
    log = (work / 'link.log').read_text('mbcs', errors='replace')
    searched = {Path(s.strip()[10:-1]).resolve() for s in log.splitlines()
                if s.strip().startswith('Searching ') and s.lower().endswith('.lib:')}
    need(searched and all(p.parent in libraries for p in searched),
         'Проверьте английские сообщения компоновщика и пути библиотек в link.log.')
    image = exe.read_bytes()
    pe = int.from_bytes(image[60:64], 'little')
    need(image[:2] == b'MZ' and image[pe:pe+6] == b'PE\0\0\x64\x86', 'Ожидался файл Windows x64.')
    return dict(compile=comp, link=link, includes=len(used), explicitLibraries=len(system),
                implicitLibraries=sorted(p.name for p in searched - set(inputs)), generated='x64',
                sourceSha256=driver.sha(source), binarySha256=driver.sha(exe))


def inspect(args, here=HERE):
    kit, driver, recipe = checked_inputs(here, args.approved)
    for root in (args.vc, args.sdk):
        kit.local(root)
        need(';' not in str(root), 'Недопустимый разделитель в пути к инструментам.')
    work = args.out
    if work is not None:
        kit.local(work)
        need(not work.exists() and work.parent.is_dir() and len(str(work)) < 145
             and ';' not in str(work) and not any(work.is_relative_to(p) for p in (here, args.vc, args.sdk)),
             'Укажите новый короткий каталог вне комплекта и инструментов.')
    result = dict(release=recipe['release'], approved=args.approved, sdk=recipe['sdk'], msvc=recipe['msvc'],
                  operation='inspect' if work is None else 'preflight', localTestOnly=True,
                  python=sys.version.split()[0], toolchainVerified=False, probe=None,
                  productExecuted=False, passed=False, **inventory(args, recipe, driver))
    if work is not None:
        work.mkdir()
    if not result['issues']:
        try:
            tools = driver.toolchain(args, recipe)
            result['toolchainVerified'] = True
            if work is not None:
                result['probe'] = probe(work, recipe, driver, tools)
            result['passed'] = True
        except subprocess.TimeoutExpired:
            result['issues'].append('Истекло время проверки. См. cl.log и link.log.')
        except ValueError as exc:
            result['issues'].append(str(exc).replace(str(work) + os.sep, ''))
        except (OSError, KeyError) as exc:
            result['issues'].append('Не завершена проверка инструментов. См. журналы. ' + type(exc).__name__)
    result['status'] = 'refused' if not result['passed'] else ('fingerprints-only' if work is None else 'compiled-x64')
    if work is not None:
        with (work / 'report.json').open('x', encoding='utf-8') as f:
            json.dump(result, f, ensure_ascii=False, indent=2)
    return result


def main():
    parser = argparse.ArgumentParser(description='Проверка среды Windows x64 для Developer до переноса набора')
    parser.add_argument('--local-test', action='store_true', required=True)
    parser.add_argument('--approved', required=True, help='Независимо проверенный SHA-256 recipe.json')
    parser.add_argument('--vc', required=True, type=Path, help='Путь к версии MSVC')
    parser.add_argument('--sdk', required=True, type=Path, help='Путь к Windows Kits/10')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--inspect-only', action='store_true', help='Только проверка файлов, без компиляции и записи')
    mode.add_argument('--out', type=Path, help='Новый каталог для пробной сборки и отчёта')
    args = parser.parse_args()
    need(os.name == 'nt' and struct.calcsize('P') == 8 and sys.version_info >= (3, 12) and sys.flags.isolated
         and sys.dont_write_bytecode and sys.flags.utf8_mode, 'Нужны Windows и Python x64 3.12+ с -I -B -X utf8.')
    result = inspect(args)
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not result['passed']:
        sys.exit(1)


if __name__ == '__main__':
    try:
        main()
    except ValueError as exc:
        sys.exit('Отказ. ' + str(exc))
    except (OSError, KeyError) as exc:
        sys.exit('Отказ. Проверьте локальные пути, права чтения и состав файлов. ' + type(exc).__name__)
