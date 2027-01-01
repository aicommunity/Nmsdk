"""Verify the same private Qt 6 media in three local Ubuntu Base trees, with no network."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def verify(media, record):
    require(not media.is_symlink() and media.is_dir(), 'Invalid medium')
    for key, name in [('start', 'StartNeuroModeler'), ('layout', 'Medium/layout.json'),
                      ('setup', 'Medium/NeuroModelerSetup')]:
        path = media/name
        require(not path.is_symlink() and sha256(path.read_bytes()).hexdigest() == record[key], name)


def test(root, media, report, out):
    kind = media.name
    pin = report['media'][kind]
    verify(media, pin)
    index = json.loads((media/'Medium/layout.json').read_bytes())
    require(index['version'] == '0.0.0.19' and index['target'] == 'linux-x64-qt6', 'Wrong medium')
    out.mkdir(mode=0o700)
    env = ['bwrap', '--die-with-parent', '--unshare-all', '--ro-bind', str(root), '/',
           '--dev', '/dev', '--proc', '/proc', '--tmpfs', '/tmp', '--ro-bind', str(media), '/mnt',
           '--bind', str(out), '/home', '--chdir', '/home', '--clearenv',
           '--setenv', 'HOME', '/home', '--setenv', 'PATH', '/usr/bin:/bin']
    result = dict(ubuntu=root.parent.name, medium=kind, layout=pin['layout'], start=pin['start'], commands=[])

    def invoke(label, args):
        job = subprocess.run(env+args, capture_output=True, timeout=220)
        row = dict(label=label, code=job.returncode, stdout=sha256(job.stdout).hexdigest(),
                   stderr=sha256(job.stderr).hexdigest())
        result['commands'].append(row)
        print(root.parent.name, kind, label, job.returncode, flush=True)
        require(not job.returncode, (label, job.stdout[-280:], job.stderr[-280:]))
        return job.stdout.decode()

    start = '/mnt/StartNeuroModeler'
    require('--wizard' in invoke('help', [start, '--help']), 'Help missing')
    if kind == 'Lite':
        return result
    common = ['--root', '/home/app', '--target', index['target'], '--approved', pin['layout']]
    full = kind == 'Full'
    options = ['full', '--preset', 'complete'] if full else ['standalone']
    reply = json.loads(invoke('install', [start, 'install', *common, '--mode', *options, '--yes', '--json']))
    require(reply['version'] == index['version'] and reply['pin'] == pin['layout'], 'Unexpected install')
    slot = result['activation'] = reply['activation'] if full else pin['layout']+'b'
    expected = (media/'Medium/layout.json').read_bytes()
    if full:
        expected = b'{"choices":"11111111","layout":'+expected.rstrip(b'\n')+b'}\n'
    require(slot == sha256(expected).hexdigest()+('d' if full else 'b')
            and (out/'app/versions'/slot/'layout.json').read_bytes() == expected, 'Unexpected activation')
    require(reply['files'] == len(index['files']) and reply['developer'] is full
            and reply.get('standalone', False) is (not full)
            and (out/'app/current').read_text().splitlines()[1] == slot, 'Unexpected edition')
    for role in (['console', 'developer-console'] if full else ['console']):
        value = invoke(role, [start, '--launch', *common[:2], '--data', '/home/data', *common[2:],
                              '--edition',
                              'developer' if full else 'base', '--activation', slot, role, '--', '--version'])
        require(value.strip() == 'NeuroModelerConsole 0.0.0.7', 'Unexpected version '+value[:130])
        result[role] = value.strip()
    program = '/home/app/versions/'+slot+'/program/'
    result['files'] = reply['files']
    for name, row in index['files'].items():
        if row['executable']:
            command = program+name
            output = invoke('ldd '+name, ['--setenv', 'LD_LIBRARY_PATH', str(Path(command).parent)+'/lib',
                                         '/usr/bin/ldd', command])
            require('not found' not in output and 'libQt6Core.so.6 =>' in output, name)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('media', 'build', 'bases', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--kinds', choices=('Full', 'Standalone', 'Lite'), nargs='+',
                        default=('Full', 'Standalone', 'Lite'))
    args = parser.parse_args()
    report = json.loads(args.build.read_bytes())
    require(report['localTest'] is True and report['releaseAuthorized'] is False, 'Local tests only')
    out = args.output.resolve()
    out.mkdir(mode=0o700)
    for kind in args.kinds:
        for version in ('22.04', '24.04', '26.04'):
            key = kind+'-'+version
            result = test(args.bases.resolve()/version/'rootfs', args.media.resolve()/kind, report, out/key)
            (out/(key+'.json')).write_text(json.dumps(result, indent=2, sort_keys=True)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
