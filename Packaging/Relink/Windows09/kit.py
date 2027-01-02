"""Internal Windows x64 experiment 0.0.0.9 (two pinned toolchains). No installer, network or product execution."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import runpy
import shutil
import sys
import uuid
import zipfile

HERE = Path(__file__).resolve().parent
VERSION = '0.0.0.9'
APPROVED = 'c2c458e6d0d01de6bd33d1b31a6ec1151265d6fe5b417547446dac9a11ea2fa8'
DRIVER = 'f81ab18d6ddc45384a5ea7561f1373dacb5632e68e92e786886063e3e17e9a6f'
LAYOUT = '3960de36a7a016f99fa2dfa499c2e1b37209b6a4fe1cb411a334642cd75fdcee'
FULL = '689eac5f01522952ae1c11a63dd753266cd89301ea67da2c6712c81a4f12fda5'
SOURCE_PLAN = '477e9b92d38f76429a8682149da3e58aaf9babb928e9cb44c5cfbcaf7f6d73d1'
POLICY = 'c102a9227aa9c355ef8c158212a4859ba7b6bc04892e92d8219ca5bd660bae8b'
PROFILE = '19de7e4a89ec2be3e2e9259dc1dc90547c90a1295a246a875b873ae8d6f359aa'
NINJA = '591577ca5148d2db58c17731db0c222757ef99fa9f9e6dfd8a1d2360236ae4d6'
CACHE = 'd6ba09b1e05838959b9d038d6bcfcb67ea65188b05ed269bd13b3b914daf0a31'
REMOVED = {
    'NeuroModeler': '7186038cf41c4ada362224b30fcac78284f2e02a297b5acce1b32af88e0b3923',
    'NeuroModelerConsole': 'ae00f2b46aa9da6a048b221d4bd1b830e786f96ea1363815d35269f3590e5612',
    'PublicRegistryProbe': 'f7c7c7f27c04c72528098df15682a05b24de7330f5687da84d1f95f7207667a8',
}
LIBRARIES = {'build': ['NeuroModelerDesktop.lib', 'NeuroModelerExperimentContract.lib', 'NeuroModelerPortalCore.lib', 'Nmsdk-MotionControlLib.core.lib', 'Nmsdk-PulseLib.core.lib', 'Rdk-BasicLib.qt.lib', 'Rdk-CvBasicLib.qt.lib', 'Rdk-HardwareLib.gui.lib', 'Rdk-HardwareLib.qt.lib', 'rdk.llm.core.lib', 'rdk.static.qt.lib'], 'qt': ['Qt5Charts.lib', 'Qt5Concurrent.lib', 'Qt5Core.lib', 'Qt5Gui.lib', 'Qt5Network.lib', 'Qt5SerialPort.lib', 'Qt5Sql.lib', 'Qt5Svg.lib', 'Qt5Test.lib', 'Qt5Widgets.lib', 'Qt5Xml.lib', 'qtmain.lib'], 'deps': ['boost_atomic-vc143-mt-x64-1_92.lib', 'boost_chrono-vc143-mt-x64-1_92.lib', 'boost_container-vc143-mt-x64-1_92.lib', 'boost_date_time-vc143-mt-x64-1_92.lib', 'boost_filesystem-vc143-mt-x64-1_92.lib', 'boost_program_options-vc143-mt-x64-1_92.lib', 'boost_thread-vc143-mt-x64-1_92.lib', 'gflags.lib', 'glog.lib', 'libcurl.lib', 'z.lib']}
PLATFORM = 'Bin/Platform/Developer-Win/'
EXAMPLE = 'Developer/PulseExample/'


def need(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(item):
    if isinstance(item, bytes):
        return hashlib.sha256(item).hexdigest()
    with item.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def lf(path):
    return digest(path.read_bytes().replace(b'\r\n', b'\n'))


def local(value):
    p = Path(value)
    need(p.is_absolute() and len(p.drive) == 2 and '..' not in p.parts, 'Укажите абсолютный локальный путь.')
    need(not any(d.is_symlink() or os.path.isjunction(d) for d in [p, *p.parents]), 'Ссылка в локальном пути.')
    return p


def check_inputs(approved, root):
    need(approved == APPROVED, 'Неизвестная редакция.')
    manifest, script = root / 'recipe.json', root / 'rebuild.py'
    need(digest(manifest) == APPROVED and digest(script) == DRIVER, 'Изменено описание или сценарий.')
    recipe = json.loads(manifest.read_bytes())
    need(recipe['layout'] == LAYOUT and recipe['release'] == VERSION and recipe['schema'] == 1
         and set(recipe['targets']) == set(REMOVED) and recipe['dependencies']['rebuild.py'] == DRIVER,
         'Неверная версия.')
    return recipe


def check_profile(src):
    policy_dir = src / 'Scripts/Distribution'
    checker = policy_dir / 'public_profile.py'
    need(lf(checker) == PROFILE and lf(policy_dir / 'public_inputs.json') == POLICY, 'Изменён профиль.')
    api = runpy.run_path(str(checker), run_name='_check_profile')
    table = api['read_policy']()

    def read(name):
        return api['verified_file'](src, name).read_bytes()

    protected = api['check_guards'](table, read)
    api['check_units'](table, read, protected, True)
    return table


def objects(build, recipe):
    # The reviewed Ninja file is read as data. Use its relative object order,
    # never its original absolute paths, nor the Ninja executable.
    ninja = build / 'build.ninja'
    need(digest(ninja) == NINJA and digest(build / 'CMakeCache.txt') == CACHE, 'Изменена конфигурация сборки.')
    lines = ninja.read_text('utf-8').splitlines()
    result = {}
    for app, pin in REMOVED.items():
        marker = ': CXX_EXECUTABLE_LINKER__' + app + '_Release '
        rows = [s for s in lines if s.startswith('build ') and marker in s]
        need(len(rows) == 1, 'Нужна единственная цель.')
        items = rows[0].split(marker)[1].split(' |')[0].split()
        tokens = [k for k in recipe['targets'][app]['inputs'] if k == '@factory' or k.startswith('obj/')]
        need(tokens.count('@factory') == 1 and len(items) == len(tokens), 'Неверное число объектов.')
        for name, token in zip(items, tokens, strict=True):
            f = build / name
            need(f.is_relative_to(build) and '..' not in f.parts and f.suffix == '.obj', 'Внешний объект.')
            if token == '@factory':
                need(f.name == 'Factory.cpp.obj' and digest(f) == pin, 'Не найдена заменяемая фабрика.')
            else:
                need(f.name != 'Factory.cpp.obj' and result.setdefault(token, f) == f, 'Коллизия объектов.')
    return result


def payload(args, recipe):
    need(digest(args.full) == FULL and digest(args.plan) == SOURCE_PLAN, 'Изменены носитель или план.')
    plan = json.loads(args.plan.read_bytes())
    result = {}
    with zipfile.ZipFile(args.full) as z:
        raw = z.read('layout.json')
        need(digest(raw) == LAYOUT, 'Описание поставки.')
        layout = json.loads(raw)
        files = layout['files']
        need(plan['version'] == layout['version'] == VERSION and layout['qt'] == '5.15.2'
             and layout['target'] == 'win-x64-qt5', 'Платформа.')
        setup = layout['setup']['name']
        need(set(files) | {setup} == set(plan['files']) and layout['setup']['sha256'] == plan['files'][setup]['sha256']
             and all(v['sha256'] == plan['files'][n]['sha256'] for n, v in files.items()), 'Расхождение с планом.')
        for app in ('NeuroModeler', 'NeuroModelerConsole'):
            need(digest(args.build / 'runtime/Release' / (app + '.exe')) == files[PLATFORM + app + '.exe']['sha256'],
                 'Испытана другая программа.')
        for part in ('base', 'developer'):
            desc = layout['parts'][part]
            data = z.read(desc['path'])
            need(digest(data) == desc['sha256'] and len(data) == desc['size'], 'Пакет.')
            if part == 'base':
                continue
            need(desc['requiresBase'] == layout['parts']['base']['sha256'], 'Совместимость.')
            with zipfile.ZipFile(io.BytesIO(data)) as archive:
                for key in recipe['dependencies']:
                    group, _, name = key.partition('/')
                    if group not in ('runtime', 'course', 'Example01'):
                        continue
                    member = {'runtime': PLATFORM + name, 'course': EXAMPLE + name,
                              'Example01': EXAMPLE + key}[group]
                    content = archive.read(member)
                    record = files[member]
                    need(record['part'] == part and len(content) == record['size'] and digest(content) == record['sha256'],
                         'Неверное содержимое архива.')
                    if group == 'course':
                        need(lf(args.source / member) == digest(content.replace(b'\r\n', b'\n')), 'Исходник примера.')
                    result[key] = content
                version = json.loads(archive.read(EXAMPLE + 'SourceVersion.json'))
                need(version['profileSha256'] == POLICY, 'Иной профиль примера.')
    return result


def plan(args, recipe):
    policy = check_profile(args.source)
    result = objects(args.build, recipe)
    result.update(payload(args, recipe))
    result['rebuild.py'] = HERE / 'rebuild.py'
    for k in recipe['dependencies']:
        if k.startswith('lib/'):
            # Two different Qt releases can be present at the same time.
            # Only use the exact provider from this approved Ninja configuration.
            providers = dict(build=args.build / 'lib/Release', qt=args.qt / 'lib', deps=args.deps / 'lib')
            name = Path(k).name
            matches = [providers[owner] / name for owner, files in LIBRARIES.items() if name in files]
            need(len(matches) == 1 and matches[0].is_file(), 'Ошибка выбора библиотеки по её источнику.')
            result[k] = matches[0]
        elif k.startswith('Assets/'):
            item = args.build / 'Public' / k
            need(lf(item) == policy['assets'][k.removeprefix('Assets/')], 'Ресурс.')
            result[k] = item
        elif k == 'sdk/AppDefs.h':
            result[k] = args.source / 'App/NeuroModeler/NeuroModelerAppDefs.h'
        elif k.startswith('sdk/Rdk/'):
            result[k] = args.source / k.removeprefix('sdk/')
        elif k.startswith('sdk/external/'):
            result[k] = args.deps / 'include' / k.removeprefix('sdk/external/')
    need(result.keys() == recipe['dependencies'].keys(), 'Неполный набор.')
    need(digest(args.qt / 'bin/Qt5Gui.dll') == recipe['dependencies']['runtime/Qt5Gui.dll'], 'Версия Qt.')
    for k, item in result.items():
        if isinstance(item, Path):
            need(item.is_file() and item.resolve() == item, 'Неподдерживаемая ссылка.')
        need(digest(item) == recipe['dependencies'][k], 'Изменены данные для ' + k)
    result['recipe.json'] = HERE / 'recipe.json'
    return result


def stage(destination, items, hashes):
    need(destination.parent.is_dir() and not destination.exists(), 'Требуется новый каталог.')
    tmp = destination.with_name('.partial-' + uuid.uuid4().hex)
    tmp.mkdir()
    for name, data in items.items():
        p = tmp / name
        need(p.is_relative_to(tmp) and '..' not in p.parts, 'Недопустимое имя.')
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open('xb') as f:
            if isinstance(data, bytes):
                f.write(data)
            else:
                with data.open('rb') as stream:
                    shutil.copyfileobj(stream, f, 2 ** 20)
        need(digest(p) == hashes[name], 'Ошибка копирования.')
    # On Windows rename refuses an existing destination, including an empty one.
    tmp.rename(destination)


def command():
    p = argparse.ArgumentParser(description='Внутренняя проверка Windows x64, версия ' + VERSION)
    sub = p.add_subparsers(dest='operation', required=True)
    for name in ('plan', 'stage', 'verify', 'build'):
        s = sub.add_parser(name)
        s.add_argument('--local-test', action='store_true', required=True)
        s.add_argument('--approved', required=True)
        for arg in ('vc', 'sdk'):
            s.add_argument('--' + arg, required=True, type=local)
        if name in ('stage', 'plan'):
            for arg in ('source', 'build', 'qt', 'deps', 'plan', 'full'):
                s.add_argument('--' + arg, required=True, type=local)
        if name in ('verify', 'build', 'stage'):
            s.add_argument('--kit', required=True, type=local)
        if name == 'build':
            s.add_argument('--out', required=True, type=local)
            s.add_argument('--component', type=local)
    return p.parse_args()


def execute(args):
    need(os.name == 'nt' and sys.version_info >= (3, 12) and sys.flags.isolated and sys.dont_write_bytecode
         and sys.flags.utf8_mode, 'Нужны Windows и Python 3.12+ с -I -B -X utf8.')
    need(args.local_test, 'Доступен только локальный испытательный режим.')
    producing = args.operation in ('plan', 'stage')
    root = HERE if producing else args.kit
    recipe = check_inputs(args.approved, root)
    driver = runpy.run_path(str(root / 'rebuild.py'), run_name='_kit_driver')
    # Objects originate from a separate approved build. Compiling Factory.cpp
    # requires the exact consumer tools, even if a previous release was compatible.
    tools = recipe['producer'] if producing else recipe
    need(args.vc.name == tools['msvc'] and tools['sdk'] == recipe['sdk'], 'Неверная среда.')
    driver['toolchain'](args, dict(recipe, tools=tools['tools']))
    if producing:
        items = plan(args, recipe)
        total = sum(len(v) if isinstance(v, bytes) else v.stat().st_size for v in items.values())
        if args.operation == 'stage':
            for other in (args.source, args.build, args.qt, args.deps, args.vc, args.sdk, HERE,
                          args.full.parent, args.plan.parent):
                need(not args.kit.is_relative_to(other), 'Выберите каталог вне исходной среды.')
            need(shutil.disk_usage(args.kit.parent).free > total + 128 * 2 ** 20, 'Недостаточно места.')
            stage(args.kit, items, {**recipe['dependencies'], 'recipe.json': APPROVED})
    else:
        if args.operation == 'build':
            need(not any(args.out.is_relative_to(p) for p in (args.vc, args.sdk, HERE, root)), 'Выберите отдельное назначение.')
            driver['build'](args)
        else:
            driver['verify'](args.approved)
        items = [root / k for k in (*recipe['dependencies'], 'recipe.json')]
        total = sum(p.stat().st_size for p in items)
    return dict(operation=args.operation, version=VERSION, approved=APPROVED, layout=LAYOUT,
                files=len(items), bytes=total, localTestOnly=True, productExecuted=False)


if __name__ == '__main__':
    try:
        print(json.dumps(execute(command()), sort_keys=True))
    except ValueError as exc:
        sys.exit('Отказ. ' + str(exc))
    except (OSError, KeyError, zipfile.BadZipFile) as exc:
        sys.exit('Отказ. Проверьте локальные пути, файлы и версию комплекта. ' + type(exc).__name__)
