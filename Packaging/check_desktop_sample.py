"""Read seven representative projects once from a verified Standalone. No installation."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tarfile
import tempfile
import zipfile


SAMPLE = (
    'SpikeSamples/NM-Neurons/Article2022/Fig5/project.ini',
    'StructuralTraining/Catalog/Profiles/Iris2022/project.ini',
    'SpikeSamples/MC-Muscles/MC-M-01-EyeMuscle/Project.ini',
    'SpikeSamples/NM-Neurons/CableModel/CableModelTest/Project.ini',
    'SpikeSamples/NM-Neurons/CableModel/CableNeuronMulti_Lengths_ver94/project.ini',
    'StructuralTraining/PCAReplay/Project.ini',
    'StructTrainAutoPreset/Comparison/22/B/project.ini',
)
PROJECTS = tuple('Bin/Configs/' + key for key in SAMPLE)
TARGETS = {'win32': ('win-x64-qt5', 'Win', '.exe'), 'linux': ('linux-x64-qt6', 'Linux', '')}


def need(ok, what):
    if not ok:
        raise ValueError(what)


def digest(blob):
    return sha256(blob).hexdigest()


def intake(archive, pin):
    """Check trusted archive bytes before reading any inputs, including the console."""
    raw = archive.read_bytes()
    need(digest(raw) == pin, 'Wrong Standalone SHA-256')
    members = {'layout.json', 'payload/console.zip', 'payload/examples.zip'}
    if sys.platform == 'win32':
        with zipfile.ZipFile(BytesIO(raw)) as z:
            contents = {key: z.read(key) for key in members}
    else:
        with tarfile.open(fileobj=BytesIO(raw), mode='r:gz') as tar:
            contents = {key: tar.extractfile('Standalone/Medium/' + key).read() for key in members}
    doc = json.loads(contents['layout.json'])
    need(doc['target'] == TARGETS[sys.platform][0] and doc['distribution'] == 'standalone'
         and doc['schema'] == 2, 'Wrong platform or medium')
    prefixes = tuple(k.rsplit('/', 1)[0] + '/' for k in PROJECTS)
    records = {k: v for k, v in doc['files'].items()
               if v['part'] == 'console' or (v['part'] == 'examples' and k.startswith(prefixes))}
    need({k for k in records if k.lower().endswith('/project.ini')} == set(PROJECTS), 'Different project set')
    files = {}
    for part in ('console', 'examples'):
        key = 'payload/' + part + '.zip'
        need(digest(contents[key]) == doc['parts'][part]['sha256'], 'Wrong component: ' + part)
        with zipfile.ZipFile(BytesIO(contents[key])) as z:
            for name, row in records.items():
                if row['part'] != part:
                    continue
                need(re.fullmatch(r'[A-Za-z0-9._/-]+', name)
                     and not {'', '.', '..'}.intersection(name.split('/')), 'Unexpected file path')
                body = z.read(name)
                need(digest(body) == row['sha256'] and len(body) == row['size'], 'Wrong input: ' + name)
                files[name] = body
    need(files.keys() == records.keys(), 'Incomplete selection')
    return doc['version'], files


def invoke(root, console, option, argument=None):
    if sys.platform == 'win32':
        system = Path(os.environ['SystemRoot'])
        home = root/'home'
        env = {k: os.environ[k] for k in ('SystemDrive', 'SystemRoot', 'WINDIR', 'OS', 'PATHEXT',
                                          'PROCESSOR_ARCHITECTURE', 'NUMBER_OF_PROCESSORS') if k in os.environ}
        env.update(PATH=os.pathsep.join(map(str, [(root/console).parent, system/'System32', system])),
                   HOME=str(home), USERPROFILE=str(home), APPDATA=str(home/'Roaming'), LOCALAPPDATA=str(home/'Local'),
                   TEMP=str(root/'tmp'), TMP=str(root/'tmp'), QT_QPA_PLATFORM='offscreen',
                   NMSDK_LLM_ENABLE='0', PYTHON_MANAGER_AUTOMATIC_INSTALL='false')
        argv = [root/console, option] + ([root/argument] if argument else [])
        options = dict(creationflags=subprocess.CREATE_NO_WINDOW, env=env)
    else:
        # A read-only kit, no host profile and no network. Logs belong in the private job.
        argv = ['/usr/bin/bwrap', '--unshare-all', '--new-session', '--die-with-parent', '--cap-drop', 'ALL',
                '--ro-bind', '/usr/lib', '/usr/lib', '--ro-bind', '/usr/lib64', '/usr/lib64',
                '--symlink', 'usr/lib', '/lib', '--symlink', 'usr/lib64', '/lib64',
                '--ro-bind', '/etc/ld.so.cache', '/etc/ld.so.cache', '--proc', '/proc', '--dev', '/dev',
                '--tmpfs', '/tmp', '--ro-bind', str(root), '/kit', '--bind', str(root/'home'), '/home',
                '--bind', str(root/'events'), '/kit/Bin/Platform/Linux/EventsLog', '--chdir', '/home',
                '--clearenv', '--setenv', 'HOME', '/home', '--setenv', 'LC_ALL', 'C.UTF-8',
                '--setenv', 'LD_LIBRARY_PATH', '/kit/Bin/Platform/Linux/lib',
                '--setenv', 'QT_QPA_PLATFORM', 'offscreen', '/kit/' + console, option]
        if argument:
            argv.append('/kit/' + argument)
        options = {}
    result = subprocess.run(argv, cwd=root/'home', stdin=subprocess.DEVNULL, capture_output=True,
                            timeout=45, **options)
    output = result.stdout + result.stderr
    need(result.returncode == 0, (option, argument, result.returncode, output[-480:]))
    return output


def parse(body):
    def number(label):
        field = re.findall(rb'(?m)^\s*' + label + rb':\s*(\d+)\s*$', body)
        need(len(field) == 1, ('Invalid diagnostic', label))
        return int(field[0])
    errors, warnings = number(b'Errors'), number(b'Warnings')
    need(b'Configuration is VALID' in body and b'Configuration is INVALID' not in body and errors == 0,
         'Invalid project')
    return dict(errors=errors, warnings=warnings, output=digest(body))


def run(archive, pin, scratch):
    version, files = intake(archive, pin)
    target, system, ext = TARGETS[sys.platform]
    console = f'Bin/Platform/{system}/NeuroModelerConsole{ext}'
    cases = {}
    with tempfile.TemporaryDirectory(dir=scratch) as name:
        root = Path(name).resolve()
        for folder in ('home/Roaming', 'home/Local', 'events', 'tmp', f'Bin/Platform/{system}/EventsLog'):
            (root/folder).mkdir(parents=True)
        for key, blob in files.items():
            dest = root/key
            need(dest.resolve() == dest and dest.is_relative_to(root), 'Destination outside test')
            dest.parent.mkdir(exist_ok=True, parents=True)
            with dest.open('xb') as out:
                out.write(blob)
        if system == 'Linux':
            (root/console).chmod(0o500)
        output = invoke(root, console, '--version')
        need(re.search(rb'(?<![.0-9])' + re.escape(version.encode()) + rb'(?![.0-9])', output),
             ('Console version mismatch', output[-320:]))
        for project in PROJECTS:
            cases[project] = parse(invoke(root, console, '--check-config', project))
        for key, blob in files.items():
            need((root/key).read_bytes() == blob, 'Modified input: ' + key)
        projects = {k: digest(v) for k, v in files.items() if k.startswith('Bin/Configs/')}
    return dict(target=target, version=version, archive=pin, console=digest(files[console]), inputs=projects,
                checks=cases, inputsUnchanged=True, installed=False, calculated=False)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    cli.add_argument('--archive', type=Path, required=True)
    cli.add_argument('--archive-sha256', required=True)
    cli.add_argument('--scratch', type=Path, required=True, help='existing private temporary directory')
    args = cli.parse_args()
    print(json.dumps(run(args.archive, args.archive_sha256, args.scratch), indent=2, sort_keys=True))
