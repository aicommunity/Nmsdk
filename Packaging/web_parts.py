"""Build the four web packages from the reviewed public profile. No Python on the target."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import stat
import sys
import xml.etree.ElementTree as ET

HERE = Path(__file__).resolve().parent
POLICY = HERE.parent / 'Scripts/Distribution/public_inputs.json'
GROUPS = ('portal', 'course', 'publications', 'control')
TYPES = {'.js': 'text/javascript', '.css': 'text/css', '.json': 'application/json',
         '.html': 'text/html', '.part': ''}
TOKEN = re.compile(rb'@@NM\(([a-z]+/[a-zA-Z0-9._-]+\.part)\)@@')
MAX_FILE = 8 * 1024 * 1024


def need(test, message):
    if not test:
        raise ValueError(message)


def regular(file, directory=False):
    mode = file.lstat()
    need(not getattr(mode, 'st_file_attributes', 0) & 0x400 and
         (stat.S_ISDIR(mode.st_mode) if directory else stat.S_ISREG(mode.st_mode)),
         'Unexpected link or file kind: ' + str(file))


def read_assets(root):
    policy = json.loads(POLICY.read_bytes())['assets']
    regular(root, True)

    def approved(key):
        need(key in policy, 'Unreviewed source: ' + key)
        file = root / key
        for parent in file.relative_to(root).parents:
            regular(root / parent, True)
        regular(file)
        data = file.read_bytes()
        if not key.endswith(('.dat', '.png')):
            data = data.replace(b'\r\n', b'\n')
        need(sha256(data).hexdigest() == policy[key], 'Public resource mismatch: ' + key)
        return data

    base = 'App/ResearchPortal/'
    result = {}
    for entry in ET.fromstring(approved(base + 'Portal.qrc')).iter('file'):
        name = entry.attrib['alias']
        key = ('Bin/Help/ru/' if name.startswith('components/') else base + 'web/') + name
        need(name not in result, 'Duplicate alias')
        result[name] = approved(key)
    guide = ET.fromstring(approved(base + 'Guide.qrc'))
    for entry in guide.iter('file'):
        approved('Bin/Help/ru/training/' + entry.attrib['alias'])
    for key in (base + 'data/Fig5.json', base + 'data/Iris2022.json',
                'Bin/Configs/NeuronLab/References/Fig5.dat'):
        approved(key)
    return result


def expand(files, body, enabled, depth=0):
    """Reference composition for the offline acceptance test and build checks."""
    def insert(match):
        key = match[1].decode('ascii')
        need(key in files and depth < 4, 'Unknown or recursive fragment: ' + key)
        if key.partition('/')[0] not in enabled:
            return b''
        return expand(files, files[key], enabled, depth + 1)

    body = TOKEN.sub(insert, body)
    need(b'@@NM' not in body and len(body) <= MAX_FILE, 'Invalid web template')
    return body


def validate(parts, aliases):
    need(set(parts) == set(GROUPS) and all(parts.values()), 'Invalid portal groups')
    routes, files, referenced = {}, {}, set()
    for group in GROUPS:
        for name, body in parts[group].items():
            need(re.fullmatch(r'(components/)?[a-zA-Z0-9_-][a-zA-Z0-9_.-]{0,88}', name)
                 and Path(name).suffix in TYPES and body and len(body) <= MAX_FILE, 'Invalid alias: ' + name)
            body.decode('utf-8')
            key = group + '/' + name
            files[key] = body
            referenced.update(item.decode('ascii') for item in TOKEN.findall(body))
            if not name.endswith('.part'):
                need(name not in routes, 'Duplicate HTTP path: ' + name)
                routes[name] = group
    need(len({key.lower() for key in files}) == len(files), 'Duplicate package path')
    need(set(routes) == set(aliases), 'Web route list changed')
    need(referenced == {key for key in files if key.endswith('.part')}, 'Missing or unused fragment')
    for name, group in routes.items():
        owner = ('course' if name.startswith('course') else
                 'publications' if name.startswith(('research.', 'Science', 'iris.')) else
                 'control' if name.startswith(('network.', 'dispatch.')) else 'portal')
        need(group == owner, 'Wrong owner: ' + name)
    for mask in range(1, 8):
        enabled = {'portal'} | {part for bit, part in enumerate(GROUPS[1:]) if (1 << bit) & mask}
        for name, group in routes.items():
            if group in enabled:
                body = expand(files, files[group + '/' + name], enabled)
                need(body, 'Empty web response')
                if name == 'index.html':
                    need(body.count(b'data-dispatch="off"') == 1, 'Invalid workspace marker')
    return dict(sorted(files.items()))


def generate(root):
    # The build runs with -I. Use the reviewed sibling script, never the caller's working directory.
    sys.path.insert(0, str(HERE))
    try:
        from web_fragments import split
    finally:
        sys.path.pop(0)
    source = read_assets(root)
    aliases = set(source)
    return validate(split(source), aliases)


def header(files):
    table = []
    for key, body in sorted(files.items()):
        mime = TYPES[Path(key).suffix]
        table.append('    {"%s", "%s", %d, "%s"},\n' % (key, mime, len(body), sha256(body).hexdigest()))
    return ''.join(table).encode('ascii')


def write(file, data, verify):
    if file.exists() or file.is_symlink():
        regular(file)
        if file.read_bytes() == data:
            return
    need(not verify, 'Stale or missing portal file: ' + str(file))
    file.write_bytes(data)


def stage(output, files, verify=False):
    folders = {str(p.as_posix()) for key in files for p in Path(key).parents}
    if not verify:
        output.mkdir(parents=True, exist_ok=True)
    regular(output, True)

    def visit(folder):
        for file in folder.iterdir():
            key = file.relative_to(output).as_posix()
            need(key in folders or key in files, 'Stale portal tree. Use a fresh build directory.')
            regular(file, key in folders)
            if key in folders:
                visit(file)
    visit(output)
    for key, data in files.items():
        if not verify:
            (output / key).parent.mkdir(exist_ok=True, parents=True)
        write(output / key, data, verify)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('assets', 'output', 'header'):
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    for output in (args.output, args.header):
        need(not output.resolve().is_relative_to(args.assets.resolve()), 'Keep reviewed sources separate')
    files = generate(args.assets)
    stage(args.output, files, args.verify)
    index = header(files)
    write(args.header, index, args.verify)
    print('Portal content:', len(files), 'files. Index SHA-256:', sha256(index).hexdigest())


if __name__ == '__main__':
    main()
