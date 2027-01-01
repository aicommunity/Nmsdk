"""Check the linked executables before packaging. No application is started."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
import stat

PREFIX = b'NMSDK.DISTRIBUTION.v1|'
STANDARD = ('NeuroModeler', 'NeuroModelerConsole', 'NeuroModelerPortal',
            'NeuroModelerDispatcher', 'NeuroModelerCompute')
PROFILES = {
    'standard': STANDARD,
    'developer': STANDARD + ('NeuroModelerCourseCompute',),
    'modular': ('NeuroModelerPortal',),
    'launcher': ('NeuroModelerLauncher',),
    'installer': ('NeuroModelerSetup',),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def check_bytes(body, app, profile, version, snapshot):
    require(app in PROFILES.get(profile, ()), 'Unexpected application or profile')
    require(re.fullmatch(r'[0-9]+(?:\.[0-9]+){3}', version) and re.fullmatch(r'[a-f0-9]{64}', snapshot),
            'Expected version and SHA-256 of source archive')
    marker = PREFIX + f'{app}|{profile}|{version}|{snapshot}|'.encode('ascii') + b'\0'
    require(body.count(PREFIX) == 1 and marker in body, f'Distribution identity mismatch for {profile}/{app}')


def inspect_image(path, app, profile, version, snapshot):
    info = path.lstat()
    require(stat.S_ISREG(info.st_mode) and not getattr(info, 'st_file_attributes', 0) & 0x400,
            'Expected regular file')
    body = path.read_bytes()
    check_bytes(body, app, profile, version, snapshot)
    return dict(bytes=len(body), sha256=sha256(body).hexdigest())


def check_builds(roots, version, snapshot, windows):
    """Cover both reference portals as well as the selectable one for Lite/Full."""
    require(roots.keys() == PROFILES.keys(), 'Expected all five build roots')
    result = {}
    for kind, apps in PROFILES.items():
        for app in apps:
            folder = roots[kind]
            if app in STANDARD[:2]:
                folder = folder / 'runtime/Release'
            elif kind in ('standard', 'developer', 'modular'):
                folder = folder / 'portal/Release'
            image = folder / (app + ('.exe' if windows else ''))
            result[kind + '/' + app] = inspect_image(image, app, kind, version, snapshot)
    return dict(schema=1, version=version, snapshot=snapshot, system='windows' if windows else 'linux',
                images=result)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in PROFILES:
        parser.add_argument('--' + name, required=True, type=Path)
    parser.add_argument('--system', choices=('windows', 'linux'), required=True)
    parser.add_argument('--version', required=True)
    parser.add_argument('--snapshot-sha256', required=True)
    args = parser.parse_args()
    roots = {kind: getattr(args, kind) for kind in PROFILES}
    report = check_builds(roots, args.version, args.snapshot_sha256, args.system == 'windows')
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
