"""Internal Windows x64 experiment 0.0.0.7. No installer, network or product execution."""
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
VERSION = '0.0.0.7'
APPROVED = '624425ac6ad43c8c8ee028f0df6f18c9561d9233081bbee4cc6de6a7f67bb3c2'
DRIVER = 'f81ab18d6ddc45384a5ea7561f1373dacb5632e68e92e786886063e3e17e9a6f'
LAYOUT = '9097b811ac050c11b5d82f27c37cd62fbefe72e34d6605bdb61ad4719a261361'
FULL = '8ba3a2f77875acb6effd9a15a990890bc7854ff21e4f06e18564eb6babe564f5'
SOURCE_PLAN = '99ac37e3b52820ae7297a0388d3f6a5187b700db5094d6dc01acdf46437ad201'
POLICY = '447fbe11cb4c2e843ecb11435749bdb92f18e464816dd8b4c8baeb98e8f04c71'
PROFILE = '19de7e4a89ec2be3e2e9259dc1dc90547c90a1295a246a875b873ae8d6f359aa'
NINJA = '37cef173af5f707c220a6cc318e4e1ab17af2a3e22212111775a7941ba1854fe'
CACHE = 'a36d4e7f7f1bacf4bc1802edab1b0987782340ec134578f566aca0f7270fb38f'
REMOVED = {
    'NeuroModeler': '63a11089d2578192e6384656afe5ff994537a9e9ac24ea4d079a3e1d5e905e11',
    'NeuroModelerConsole': '460a2f4b84b5f25e047b803b9547ea3be031b349b8a0957f1f1ecf001aac62e4',
    'PublicRegistryProbe': '2237a327810a6df725e933dd2dd5848f2e95caf93b5608c8afc164ad23e5a2b9',
}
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
            options = [d / Path(k).name for d in (args.build / 'lib/Release', args.qt / 'lib', args.deps / 'lib')]
            matches = [p for p in options if p.is_file()]
            need(len(matches) == 1, 'Неоднозначная библиотека.')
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
    driver['toolchain'](args, recipe)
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
