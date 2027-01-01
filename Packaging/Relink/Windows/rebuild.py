"""Rebuild the local example with MSVC, using only this kit and the external toolchain."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys

KIT = Path(__file__).resolve().parent
SOURCES = {'DeveloperLibrary.h', 'Factory.cpp', 'Factory.h', 'NCoursePulse.h', 'PulseShape.h'}
PROGRAMS = ('NeuroModelerConsole', 'PublicRegistryProbe', 'NeuroModeler')


def check(ok, message):
    if not ok:
        raise ValueError(message)


def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def regular(path):
    return path.is_file() and path.resolve() == path and path.stat().st_nlink == 1


def verify(approved):
    path = KIT / 'recipe.json'
    check(regular(path) and sha(path) == approved, 'Неверная контрольная сумма recipe.json.')
    recipe = json.loads(path.read_bytes())
    check(recipe['schema'] == 1 and set(recipe['targets']) == set(PROGRAMS), 'Неверный формат набора.')
    approved_files = {KIT / f for f in recipe['dependencies']}
    check(len(approved_files) == len(recipe['dependencies']), 'Пути совпадают.')
    for f, digest in recipe['dependencies'].items():
        item = KIT / f
        check(item.is_relative_to(KIT) and '..' not in item.parts and regular(item) and sha(item) == digest,
              'Нарушена целостность элемента ' + f)
    extras = {p for p in KIT.rglob('*') if not p.is_dir()} - approved_files - {path}
    check(not extras and not any(p.is_symlink() or os.path.isjunction(p) for p in KIT.rglob('*')),
          'Набор содержит посторонние файлы или ссылки.')
    return recipe


def toolchain(args, recipe):
    vc = (args.vc or Path(os.environ['ProgramFiles']) / 'Microsoft Visual Studio/18/Community/VC/Tools/MSVC'
          / recipe['msvc']).resolve()
    kit = (args.sdk or Path(os.environ['ProgramFiles(x86)']) / 'Windows Kits/10').resolve()
    sdk = recipe['sdk']
    binaries = [vc / 'bin/Hostx64/x64', kit / 'bin' / sdk / 'x64']
    headers = [vc / 'include'] + [kit / 'Include' / sdk / k for k in ('ucrt', 'um', 'shared', 'winrt', 'cppwinrt')]
    libraries = [vc / 'lib/x64', kit / 'Lib' / sdk / 'um/x64', kit / 'Lib' / sdk / 'ucrt/x64']
    check(all(p.is_dir() for p in headers + libraries + binaries), 'Не найдены средства сборки для x64.')
    for tool, digest in recipe['tools'].items():
        exe = binaries[0 if tool in ('cl.exe', 'link.exe') else 1] / tool
        check(sha(exe) == digest, 'Проверьте версию ' + tool)
    system = {}
    for filename, digest in recipe['system'].items():
        files = [p / filename for p in libraries if (p / filename).is_file()]
        check(len(files) == 1 and sha(files[0]) == digest, 'Проверьте библиотеку ' + filename)
        system[filename] = files[0]
    windows = Path(os.environ['SystemRoot'])
    env = {k: os.environ[k] for k in ('SystemRoot', 'WINDIR', 'COMSPEC', 'PATHEXT', 'SystemDrive', 'OS',
                                      'PROCESSOR_ARCHITECTURE', 'NUMBER_OF_PROCESSORS') if k in os.environ}
    paths = lambda dirs: os.pathsep.join(map(str, dirs))
    env.update(PATH=paths(binaries + [windows / 'System32', windows]), LIB=paths(libraries + [KIT / 'lib']),
               INCLUDE=paths(headers), VSLANG='1033', VSCMD_SKIP_SENDTELEMETRY='1', VCToolsInstallDir=str(vc) + '\\')
    return binaries[0], headers, libraries, system, env


def run(exe, work, lines, env):
    rsp = work / (exe.stem + '.rsp')
    log = rsp.with_suffix('.log')
    rsp.write_bytes(('\r\n'.join(lines) + '\r\n').encode('utf-16'))
    with log.open('xb') as f:
        p = subprocess.run([exe, '@' + str(rsp)], cwd=work, env=env, stdin=subprocess.DEVNULL,
                           stdout=f, stderr=subprocess.STDOUT, creationflags=subprocess.CREATE_NO_WINDOW,
                           timeout=180, check=False)
    check(p.returncode == 0, 'Код ' + str(p.returncode) + ', подробности в ' + str(log))
    return {'exit': p.returncode, 'responseSha256': sha(rsp), 'logSha256': sha(log)}


def q(path):
    return '"' + str(path) + '"'


def build(args):
    out = args.out.resolve()
    check(not out.exists() and not out.is_relative_to(KIT), 'Укажите новый каталог за пределами набора.')
    check(all(';' not in str(p) and len(str(p)) < 145 for p in (KIT, out)), 'Нужны короткие пути без точки с запятой.')
    recipe = verify(args.approved)
    bin_dir, headers, libraries, system, env = toolchain(args, recipe)
    if args.component:
        check(args.component.name == 'NCoursePulse.h' and args.component.is_file(), 'Ожидается ваша копия NCoursePulse.h.')
    course = out / 'source'
    runtime = out / 'runtime'
    out.mkdir(parents=True)
    course.mkdir()
    temp = out / 'tmp'
    temp.mkdir()
    env.update(TEMP=str(temp), TMP=str(temp), TMPDIR=str(temp))
    for f in SOURCES:
        source = args.component if args.component and f == 'NCoursePulse.h' else KIT / 'course' / f
        shutil.copyfile(source, course / f)
    shutil.copytree(KIT / 'runtime', runtime)
    shutil.copytree(KIT / 'Example01', out / 'Example01')
    source_hash = {f: sha(course / f) for f in SOURCES}
    print('Проверено содержимое набора версии ' + recipe['release'], flush=True)
    results = {}
    sdk = KIT / 'sdk'
    for app in PROGRAMS:
        work = out / 'build' / app
        work.mkdir(parents=True)
        spec = recipe['targets'][app]
        obj = work / 'Factory.cpp.obj'
        dep = work / 'factory.deps.json'
        includes = ['-I' + q(sdk / 'Rdk' / k) for k in ('Deploy/Include', 'Core', 'ThirdParty')]
        includes += ['-external:I' + q(sdk / 'external'), '-external:W0']
        if app == 'NeuroModeler':
            includes.append('/FI' + q(sdk / 'AppDefs.h'))
        command = ['/nologo', '/TP', '/c', *spec['flags'], *includes, '/Fo' + q(obj), '/Fd' + q(work / 'Factory.pdb'),
                   '/sourceDependencies', q(dep), q(course / 'Factory.cpp')]
        compilation = run(bin_dir / 'cl.exe', work, [' '.join(command)], env)
        info = json.loads(dep.read_text('utf-8-sig'))['Data']
        used = {Path(p).resolve() for p in info['Includes']}
        local = {p for p in used if p.is_relative_to(course)}
        check(Path(info['Source']).resolve() == course / 'Factory.cpp' and
              local == {course / f for f in SOURCES if f.endswith('.h')}, 'Состав исходников примера изменился.')
        other = {p for p in used if p not in local and not any(p.is_relative_to(root) for root in headers)}
        check(other and all(p.is_relative_to(sdk) for p in other), 'Включён файл вне набора или инструментов.')
        compilation.update(objectSha256=sha(obj), includes=len(used), kitIncludes=len(other), dependencySha256=sha(dep))
        inputs = [obj if k == '@factory' else system[k] if k in system else KIT / k for k in spec['inputs']]
        check(inputs.count(obj) == 1 and all(f.is_file() for f in inputs), 'Состав объектных файлов изменился.')
        exe = runtime / (app + '.exe')
        resolved = work / 'resolved.rsp'
        options = ['/nologo', '/VERSION:0.0', *spec['link'], '/MANIFEST:EMBED', '/VERBOSE:LIB', '/OUT:' + q(exe),
                   '/IMPLIB:' + q(work / (app + '.lib')), '/PDB:' + q(work / (app + '.pdb')),
                   '/ILK:' + q(work / (app + '.ilk')), '/LINKREPROFULLPATHRSP:' + q(resolved)]
        linking = run(bin_dir / 'link.exe', work, options + list(map(q, inputs)), env)
        check(exe.stat().st_size > 1000000 and resolved.stat().st_size > 0, 'Неполная компоновка.')
        explicit = [Path(s.strip('"')) for s in resolved.read_text('utf-16').splitlines() if s]
        check(explicit == inputs, 'Компоновщик получил другие входные файлы.')
        log = (work / 'link.log').read_text('mbcs', errors='replace')
        used_libs = {Path(s.strip()[10:-1]).resolve() for s in log.splitlines()
                     if s.strip().startswith('Searching ') and s.lower().endswith('.lib:')}
        check(used_libs and all(f.parent in [KIT / 'lib', *libraries] for f in used_libs),
              'Не удалось подтвердить пути библиотек. Нужен вывод компоновщика на английском.')
        linking.update(binarySha256=sha(exe), inputs=len(inputs), resolvedSha256=sha(resolved),
                       searchedLibraries=len(used_libs), implicitLibraries=len(used_libs - set(inputs)))
        results[app] = {'compile': compilation, 'link': linking}
        print(app, linking['binarySha256'], flush=True)
    check(verify(args.approved) == recipe and all(sha(course / f) == h for f, h in source_hash.items()),
          'Входные данные изменились во время сборки.')
    result = dict(approved=args.approved, release=recipe['release'], layout=recipe['layout'],
                  sources=source_hash, builds=results)
    (out / 'result.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n', 'utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description='Сборка примера для Windows x64 в отдельной папке.')
    parser.add_argument('--approved', required=True, help='Независимо проверенный SHA-256 recipe.json')
    parser.add_argument('--out', required=True, type=Path, help='Новый выходной каталог')
    parser.add_argument('--component', type=Path, help='Отдельный NCoursePulse.h с вашим изменением')
    parser.add_argument('--vc', type=Path, help='Каталог версии MSVC')
    parser.add_argument('--sdk', type=Path, help='Корень Windows Kits/10')
    try:
        build(parser.parse_args())
    except (OSError, ValueError, subprocess.TimeoutExpired) as e:
        sys.exit('Ошибка сборки. ' + str(e))
