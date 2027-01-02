"""Install trusted local media, disconnect, then use the installed C++ Launcher only."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess as sp
import tempfile
import zlib

WIN = os.name == 'nt'
CONTROL = 'a88cabeda92d1306e223a7fec1ae7b6cae523ff6ffc1f084483c9f0803e2495e'
FIG = 'Bin/Configs/SpikeSamples/NM-Neurons/Article2022/Fig5'


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(raw):
    return sha256(raw).hexdigest()


def check(path, stamp):
    require(not path.is_symlink() and path.is_file() and path.stat().st_nlink == 1
            and digest(path.read_bytes()) == stamp, 'Unexpected file '+str(path))


def signals(folder, archive):
    raw = archive.read_bytes()
    expected = zlib.decompress(raw[4:])
    require(len(expected) == 3200*72 == int.from_bytes(raw[:4], 'big')
            and digest(expected) == CONTROL, 'Different Fig5 archive')

    def read(name, count):
        rows = []
        text = (folder/'StatisticLog'/(name+'.Output.txt')).read_text(encoding='utf-8-sig')
        for line in text.splitlines():
            row = tuple(float(v.replace(',', '.')) for v in line.split())
            require(len(row) == count+2 and row[0] == len(rows)
                    and abs(row[1]-len(rows)/8000) <= 1e-12, 'Invalid output '+name)
            rows.append(row)
        require(len(rows) == 3200, 'Incomplete signal '+name)
        return rows

    observed = bytearray()
    for c, h, p in zip(read('CSNM', 3), read('IaF', 3), read('PGenerator', 1)):
        require(c[:2] == h[:2] == p[:2], 'Different timestamps')
        observed.extend(struct.pack('<9d', c[1], c[1]+1/8000, *c[2:], *h[2:], p[2]))
    require(expected == observed, 'Unexpected Fig5 samples')
    return digest(observed)


def verify(args, build, case, work, base):
    full = case == 'Full'
    source = args.media/case
    setup = source/build['setup']['name']
    info = build['media'][case]
    pin = info['layout']
    name = build['launcher']['name']
    launch_sha = build['launcher']['sha256']
    label = 'Windows' if WIN else base.parent.name
    doc = dict(system=label, case=case, layout=pin, launcher=launch_sha, commands=[])
    if WIN:
        home = work
        isolated = []
        attached = []
    else:
        home = Path('/home')
        isolated = ['bwrap', '--die-with-parent', '--unshare-all', '--ro-bind', base, '/', '--dev', '/dev',
                    '--proc', '/proc', '--tmpfs', '/tmp', '--bind', work, home, '--chdir', home,
                    '--clearenv', '--setenv', 'HOME', home, '--setenv', 'PATH', '/usr/bin:/bin']
        attached = [*isolated, '--ro-bind', source, '/mnt']
        check(source/'StartNeuroModeler', info['start'])
        setup = source/'Medium'/setup.name
    check(setup, build['setup']['sha256'])
    check(setup.parent/'layout.json', pin)
    index = json.loads((setup.parent/'layout.json').read_bytes())
    require(index['files'][name]['sha256'] == launch_sha, 'Launcher not bound to layout')
    root, data = home/'program', home/'data'
    app = work/'program'
    entry = app/name
    common = ['--root', root, '--target', build['target'], '--approved', pin]

    def call(key, cmd, expected=0):
        proc = sp.run(cmd, cwd=work, stdin=sp.DEVNULL, capture_output=True, timeout=220,
                      creationflags=getattr(sp, 'CREATE_NO_WINDOW', 0))
        print(label, case, key, proc.returncode, flush=True)
        require(proc.returncode == expected, (key, proc.stdout[-340:], proc.stderr[-340:]))
        doc['commands'].append(dict(step=key, code=proc.returncode, stdout=digest(proc.stdout),
                                    stderr=digest(proc.stderr)))
        return proc.stdout

    def maintain(op, *options):
        check(setup, build['setup']['sha256'])
        tool = setup if WIN else '/mnt/StartNeuroModeler'
        result = json.loads(call(op, [*attached, tool, op, *common, *options, '--yes', '--json']))
        require(result['ok'] and result['status'] == 'done' and result['operation'] == op, 'Setup response')
        return result

    options = ['full', '--preset', 'complete'] if full else ['standalone']
    installed = maintain('install', '--mode', *options)
    require(installed['files'] == len(index['files']) == info['programFiles']
            and installed['fileBytes'] == sum(r['size'] for r in index['files'].values())
            and installed['candidateBytes'] == installed['fileBytes']+build['launcher']['size']
            and installed['developer'] is full, 'Unexpected installation size or selection')
    activation = installed['activation'] if full else pin+'b'
    doc['activation'] = activation
    program = app/'versions'/activation/'program'
    check(program/name, launch_sha)
    check(entry, launch_sha)
    require(not (program/setup.name).exists() and not (app/setup.name).exists(), 'Setup installed')
    cmd = [root/name, '--root', root, '--data', data, '--target', build['target'], '--approved', pin,
           '--edition', 'developer' if full else 'base', '--activation', activation]
    # On Windows keep the entire private fixture outside the original path until
    # every child exits. On Linux the isolated command has no mount for it.
    if WIN:
        unplugged = source.with_name(case+'.disconnected')
        require(not os.path.lexists(unplugged), 'Choose a fresh media copy')
        source.rename(unplugged)
    try:
        wrong = cmd.copy()
        wrong[wrong.index(pin)] = '1'*64
        call('wrong-pin', [*isolated, *wrong, 'console', '--', '--version'], 65)
        require(not (work/'data').exists(), 'Unapproved launch created data')
        for role in (['console', 'developer-console'] if full else ['console']):
            version = call(role, [*isolated, *cmd, role, '--', '--version'])
            expected = b'NeuroModelerConsole 0.0.0.9' if WIN else b'NeuroModelerConsole 0.0.0.7'
            require(version.strip() == expected, ('Unexpected program', version[:100]))
        if not full:
            call('no-portal', [*isolated, *cmd, 'portal', '--', '--port', '0'], 65)
        trial = work/'Fig5'
        shutil.copytree(program/FIG, trial)
        require(not (trial/'StatisticLog').exists(), 'Stale data')
        call('Fig5', [*isolated, *cmd, 'console', '--', '--config', home/'Fig5/project.ini',
                      '--start-calc', '--calc-time', '0.4', '--exit-after-calc'])
        doc['trace'] = signals(trial, program/'Bin/Configs/NeuronLab/References/Fig5.dat')
        if full and not WIN:
            for role, options in [('portal', ['--port', '0']),
                                  ('dispatcher', ['--workspace', '@default', '--console', '@default',
                                                  '--fig5', '@default', '--iris2022', '@default'])]:
                reply = call(role, [*isolated, '/bin/bash', '-c', PROBE, '--', *cmd, role, '--', *options])
                if role == 'portal':
                    results = reply.decode().splitlines()[1:]
                    require(len(results) == 6 and all(' 200 ' in x for x in results[::2]), 'Offline content')
                    doc['responses'] = {row.split()[0]: st.split()[0] for row, st in zip(results[::2], results[1::2])}
                    require(doc['responses'] == PAGES, 'Different archive or page bytes')
                else:
                    require(reply.splitlines() == [b'READY', b'dispatcher'], 'Dispatcher was not ready')
        check(entry, launch_sha)
    finally:
        if WIN:
            unplugged.rename(source)
    result_file = trial/'StatisticLog/PGenerator.Output.txt'
    saved = digest(result_file.read_bytes())
    marker = work/'data/.nm-user-root'
    marker_sha = digest(marker.read_bytes())
    if not full:
        # Simulate replacement by the user after verifying the installed image.
        entry.write_bytes(b'local replacement\n')
    removed = maintain('remove')
    require(removed['retained'] == (0 if full else 1) and removed['folderRemains'] is (not full),
            'Wrong removal report')
    if full:
        require(not app.exists(), 'Unmodified launcher left behind')
    else:
        require(list(app.iterdir()) == [entry] and entry.read_bytes() == b'local replacement\n',
                'Modified file not preserved')
    check(result_file, saved)
    check(marker, marker_sha)
    doc['retained'] = removed['retained']
    doc['resultPreserved'] = True
    return doc


PAGES = {
    '/': '8235839aff72661b59137880f001870c20aebad96284d5728530cad64c5e4a5c',
    '/archive/Fig5.json': '06de9d528202532f6307088fc1b9650b6dcbe8720d690e8ea2cfe519fa1d00cf',
    '/archive/Iris2022.json': 'fd4f6df3e8fceaaf2bc37eb3372c5e001a8d87f0ae4a00b6d84c801e987c383e',
}

PROBE = r'''set -euo pipefail
[[ ! -e /mnt/Medium && ! -e /mnt/StartNeuroModeler ]]
[[ ! -e /usr/bin/python3 ]]
coproc APP { "$@" --setup-session; }
pid=$APP_PID
read -r -t 90 reply <&"${APP[0]}"
echo "$reply"
if [[ $reply == READY ]]; then
    echo 'dispatcher'
else
    [[ "$reply" =~ ^http://127\.0\.0\.1:([1-9][0-9]{0,4})/$ ]]
    port="${BASH_REMATCH[1]}"
    for path in / /archive/Fig5.json /archive/Iris2022.json; do
        exec 8<>"/dev/tcp/127.0.0.1/$port"
        printf 'GET %s HTTP/1.1\r\nHost: 127.0.0.1:%s\r\nConnection: close\r\n\r\n' "$path" "$port" >&8
        IFS= read -r -t 15 status <&8
        echo "$path $status"
        [[ "$status" == *" 200 "* ]]
        while IFS= read -r -t 15 header <&8; do [[ $header == $'\r' ]] && break; done
        /usr/bin/sha256sum <&8
        exec 8>&-
    done
fi
printf 'S' >&"${APP[1]}"
wait "$pid"'''


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    for name in ('media', 'build', 'out'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--bases', type=Path, required=not WIN)
    parser.add_argument('--cases', nargs='+', choices=('Full', 'Standalone'), default=('Full', 'Standalone'))
    args = parser.parse_args()
    args.media = args.media.resolve(strict=True)
    args.out = args.out.resolve()
    build = json.loads(args.build.read_bytes())
    require(build['version'] == '0.0.0.20' and build['target'] == ('win-x64-qt5' if WIN else 'linux-x64-qt6')
            and build['localTest'] is True and build['releaseAuthorized'] is False, 'Local test only')
    args.out.mkdir(mode=0o700)
    for base in ([None] if WIN else [args.bases.resolve()/v/'rootfs' for v in ('26.04', '24.04', '22.04')]):
        for case in args.cases:
            with tempfile.TemporaryDirectory(dir=args.out, prefix='trial-') as name:
                report = verify(args, build, case, Path(name), base)
                path = args.out/(case+'-'+report['system']+'.json')
                with path.open('x', encoding='utf-8', newline='\n') as f:
                    json.dump(report, f, sort_keys=True, indent=2)
                    f.write('\n')


if __name__ == '__main__':
    main()
