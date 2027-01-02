"""Verify the reviewed portal assets and read them from two disposable Qt portal processes."""
import argparse
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
from http.client import HTTPConnection
import json
import math
from pathlib import Path
import queue
import re
import struct
import subprocess
import tempfile
import threading

import fig5_signals as fig5
from inventory import check_content, json_object, require
import iris_protocol as iris


ROOT = Path(__file__).resolve().parents[2]
MANIFEST = ROOT / 'Docs/ResearchPortal/PortalAssets.json'
# SHA-256 of canonical [PortalAssets, PilotData]. No automatic approval on rebuild.
REVIEW = '738360151edd637a1b97a3e2acaa3b88f3d1d5f1fa79a6281cfaa0d2113ea380'
WEB = ('index.html portal.css portal.js dispatch.js plot.js '
       'course.js course-model.js course.css course.json course-starter.json course-proof.js course-developer.js '
       'iris.js iris.css network.js network.css '
       'guide.js research.js research.css ScienceCatalog.json ScienceDecisions.json components.js '
       'components.css components/ComponentGuide.json components/properties.json guide.css guide.json').split()
IMAGES = 'archive catalog initialStructure iterations recognition scale spikes steps structure threshold'.split()
HELP = '../../Bin/Help/ru/'
QRC = {
    'Portal': {k: (HELP if k.startswith('components/') else 'web/') + k for k in WEB},
    'Guide': {k + '.png': HELP + 'training/' + k + '.png' for k in IMAGES},
}
DATA = {'Fig5.json', 'Fig5.dat', 'Iris2022.json'}
INDEX, DISPATCH = '/index.html', '/dispatch.js'
MARKER = b'data-dispatch="off"'
MIME = {'.png': 'image/png', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
        '.html': 'text/html; charset=utf-8', '.json': 'application/json'}


def sha(raw):
    return sha256(raw).hexdigest()


def decode(raw):
    return json.loads(raw, object_pairs_hook=json_object)


def lf(raw):
    return raw.replace(b'\r\n', b'\n')


def qrc(name):
    entries = ''.join(f'    <file alias="{k}">{v}</file>\n' for k, v in QRC[name].items())
    return f'<RCC>\n  <qresource prefix="/{name.lower()}">\n{entries}  </qresource>\n</RCC>\n'.encode()


def check_qrc(name, raw):
    require(lf(raw) == qrc(name), f'{name}.qrc • состав, имена или источники ресурсов')


def scan(path, raw):
    text = raw.decode('utf-8-sig')
    if path == DISPATCH:
        # The 24 reviewed uses refer exclusively to pending UI edits. Leave all other text for inventory.
        for term, count in (('s.draft', 19), ('designer.draft', 3), ('draft:false', 1),
                            ('Keep any existing draft through', 1)):
            require(text.count(term) == count, 'dispatch.js • изменился контекст черновика')
            text = text.replace(term, ' ')
    check_content(text)
    if path.endswith('.json'):
        # Cover JSON string escapes as well as the literal UTF-8 input.
        check_content(json.dumps(decode(raw), ensure_ascii=False))


def frozen(path, raw, expected):
    binary = path.endswith('.png')
    require(raw and sha(raw if binary else lf(raw)) == expected, f'{path} • редакция')
    if not binary:
        scan(path, raw)


def approvals(doc, pilot):
    require(set(doc) == {'schema', 'files'} and doc['schema'] == 1 and
            set(doc['files']) == {'/' + k for k in WEB} | {'/guide/' + k + '.png' for k in IMAGES},
            'Реестр ресурсов')
    require(set(pilot['files']) == DATA, 'Состав архивов')
    require(sha(json.dumps([doc, pilot], sort_keys=True, separators=(',', ':')).encode()) == REVIEW,
            'Редакция реестра ресурсов или архивов')


def figures(files):
    manual = decode(files['/guide.json'])
    require(set(manual['figures']) == set(IMAGES), 'Иллюстрации руководства')

    def referenced(nodes):
        for node in nodes:
            if isinstance(node, list):
                if node[0] == 'img':
                    yield node[1][0]
                yield from referenced(node[2])

    images = [key for page in manual['pages'].values() for key in referenced(page['nodes'])]
    require(Counter(images) == Counter(IMAGES), 'Включение иллюстраций в страницы')
    for key in IMAGES:
        blob = files['/guide/' + key + '.png']
        require(blob.startswith(b'\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR') and 24 <= len(blob) <= 1024**2,
                f'{key} • PNG')
        w, h = struct.unpack_from('>II', blob, 16)
        require(manual['figures'][key] == dict(width=w, height=h, sha256=sha(blob)),
                f'{key} • размеры или данные рисунка')


def sources(root):
    portal = root / 'App/ResearchPortal'
    doc = decode(MANIFEST.read_bytes())
    pilot = decode((root / 'Docs/ResearchPortal/PilotData.json').read_bytes())
    approvals(doc, pilot)
    files = {}
    for name, entries in QRC.items():
        check_qrc(name, (portal / (name + '.qrc')).read_bytes())
        for alias, rel in entries.items():
            path = ('/' if name == 'Portal' else '/guide/') + alias
            files[path] = (portal / rel).read_bytes()
            frozen(path, files[path], doc['files'][path])
    figures(files)
    require(files[INDEX].count(MARKER) == 1, 'Маркер режима в index.html')
    references = root / 'Bin/Configs/NeuronLab/References'
    data = {}
    for key in sorted(DATA):
        data[key] = ((references if key.endswith('.dat') else portal / 'data') / key).read_bytes()
        require(sha(data[key]) == pilot['files'][key], f'{key} • исходный архив')
        if key.endswith('.json'):
            scan(key, data[key])
    meta = decode((references / 'Fig5.json').read_bytes())
    meta.pop('components')
    require(decode(data['Fig5.json']) == meta and meta['columns'] == fig5.COLUMNS and
            meta['rows'] == fig5.COUNT and meta['hz'] == fig5.HZ, 'Заголовок Fig5')
    raw = fig5.read_archive(references / 'Fig5.dat')
    project = decode((root / 'Bin/Configs/StructuralTraining/Catalog/catalog.json').read_bytes())
    control = decode((root / 'Docs/GUI/ExperimentCatalog/Results/IrisCompatibility/Iris2022.json').read_bytes())
    iris.verify_records(iris.project_entry(project), decode(data['Iris2022.json']), control)
    return files, data, raw


def check_fig5(body, meta, raw):
    reply = decode(body)
    samples = reply.pop('samples', None)
    require(json.dumps(reply, sort_keys=True) == json.dumps(meta, sort_keys=True)
            and type(samples) is list and len(samples) == meta['rows'], 'Fig5 • описание и размер')
    for tick, (row, original) in enumerate(zip(samples, fig5.ROW.iter_unpack(raw), strict=True)):
        require(type(row) is list and len(row) == len(original) and
                all(type(x) in (float, int) and math.isfinite(x) for x in row) and list(original) == row,
                f'Fig5 • результат GET на такте {tick}')


def routes(files, data, workspace):
    table = dict(files)
    if workspace:
        table[INDEX] = table[INDEX].replace(MARKER, b'data-dispatch="on"')
    else:
        table[DISPATCH] = None  # The only declared asset that must not be served in this mode.
    table['/'] = table[INDEX]
    table['/archive/Iris2022.json'] = data['Iris2022.json']
    table['/archive/Fig5.json'] = data['Fig5.json']  # header; compare every decoded sample separately
    return table


class ResourceMismatch(ValueError):
    """Only carry a public route from the local inventory, never the received contents."""

    def __init__(self, path):
        self.route = path
        super().__init__(f'{path} • содержимое ответа не совпадает с исходным файлом')


def response(path, expected, raw, status, mime, body):
    if expected is None:
        require(status == 404 and body == b'404 Not Found\n', 'dispatch.js • режим без диспетчера')
        return
    require(status == 200 and mime == MIME[Path(INDEX if path == '/' else path).suffix],
            f'{path} • статус или тип ресурса')
    if path == '/archive/Fig5.json':
        check_fig5(body, decode(expected), raw)
    elif body != expected:
        raise ResourceMismatch(path)

def negatives():
    """Reject synthetic local mutations only. Nothing here is sent to the running portal."""
    checks = []

    def refuse(label, func, *args):
        try:
            func(*args)
        except ValueError:
            checks.append(label)
        else:
            raise ValueError(f'Пропущена подмена • {label}')

    for name in QRC:
        body = qrc(name)
        refuse(name + '-extra', check_qrc, name, body.replace(
            b'</qresource>', b'<file alias="extra">web/new.html</file></qresource>'))
        refuse(name + '-renamed', check_qrc, name, body.replace(b'>web/' if name == 'Portal' else b'>../../',
                                                             b'>other/', 1))
    frozen('/sample.js', b'x\r\n', sha(b'x\n'))
    refuse('replaced', frozen, '/sample.js', b'y\r\n', sha(b'x\n'))
    refuse('draft-non-dispatch', scan, '/other.js', b'const a = s.draft')
    allowed = b's.draft '*19 + b'designer.draft '*3 + b'draft:false Keep any existing draft through'
    scan(DISPATCH, allowed)
    refuse('draft-unreviewed', scan, DISPATCH, allowed + b' draft')
    refuse('escaped', scan, '/other.json', br'{"note":"\u0064raft"}')
    example = {INDEX: MARKER, DISPATCH: b'script'}
    data = {'Iris2022.json': b'{}', 'Fig5.json': b'{}'}
    off = routes(example, data, False)
    on = routes(example, data, True)
    refuse('wrong-mode', response, DISPATCH, off[DISPATCH], b'', 200, MIME['.js'], b'script')
    refuse('wrong-marker', response, '/', on['/'], b'', 200, MIME['.html'], off['/'])
    refuse('wrong-archive', response, '/archive/Iris2022.json', b'{}', b'', 200, MIME['.json'], b'[]')
    meta, row = {'rows': 1, 'columns': fig5.COLUMNS}, [0] * 9
    raw = fig5.ROW.pack(*row)
    check_fig5(json.dumps(dict(meta, samples=[row])), meta, raw)
    for name, value in (('signal', 1), ('bool', False)):
        refuse(name, check_fig5, json.dumps(dict(meta, samples=[row[:8] + [value]])), meta, raw)
    refuse('columns', check_fig5, json.dumps(dict(meta, columns=fig5.COLUMNS[::-1], samples=[row])), meta, raw)
    return checks


@contextmanager
def serve(exe, workspace):
    with tempfile.TemporaryDirectory(prefix='nm-assets-') as name:
        cmd = [str(exe), '--port', '0']
        if workspace:
            folder = Path(name).resolve() / 'workspace'
            folder.mkdir()
            cmd.extend(['--workspace', str(folder)])
        with subprocess.Popen(cmd, cwd=name, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE) as proc:
            try:
                line = queue.Queue()
                threading.Thread(target=lambda: line.put(proc.stdout.readline(128)), daemon=True).start()
                try:
                    ready = line.get(timeout=15).strip()
                except queue.Empty as exc:
                    raise RuntimeError('Портал не сообщил адрес') from exc
                m = re.fullmatch(rb'http://127\.0\.0\.1:([1-9]\d{0,4})/', ready)
                require(m and int(m[1]) <= 65535 and proc.poll() is None, 'Не удалось запустить локальный портал')
                yield proc, int(m[1])
            finally:
                if proc.poll() is None:
                    proc.terminate()
                    try:
                        proc.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        proc.kill()
                        proc.wait()


def exercise(exe, files, data, raw, workspace):
    seen = {}
    with serve(exe, workspace) as (proc, port):
        for path, expected in routes(files, data, workspace).items():
            require(proc.poll() is None, 'Тестовый портал остановлен')
            con = HTTPConnection('127.0.0.1', port, timeout=5)
            try:
                con.request('GET', path)
                reply = con.getresponse()
                body = reply.read()
                require(reply.getheader('Content-Length') == str(len(body)), f'{path} • длина ответа')
                response(path, expected, raw, reply.status, reply.getheader('Content-Type'), body)
                seen[path] = dict(status=reply.status, bytes=len(body), sha256=sha(body))
            finally:
                con.close()
        require(proc.poll() is None, 'Портал завершился при чтении')
    return seen


def verify_executable(exe, files, data, raw):
    """Check the selected build in both modes without opening a participant workspace."""
    exe = exe.resolve(strict=True)
    folder = exe.parent / 'data'
    require({p.name for p in folder.iterdir()} == DATA and
            all((folder / k).is_file() and (folder / k).read_bytes() == v for k, v in data.items()),
            'В поставленной папке data должны быть ровно три проверенных файла')
    pin = sha(exe.read_bytes())
    served = {}
    for workspace in (False, True):
        served['workspace' if workspace else 'default'] = exercise(exe, files, data, raw, workspace)
    require(sha(exe.read_bytes()) == pin, 'Программа портала изменилась во время проверки')
    return dict(exeSha256=pin, served=served)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--exe', type=Path, help='NeuroModelerPortal from the tested build')
    mode.add_argument('--static-only', action='store_true', help='Check sources only; no HTTP')
    args = parser.parse_args()
    files, data, raw = sources(ROOT)
    report = dict(review=REVIEW, embedded=len(files), illustrations=len(IMAGES), data={k: sha(b) for k,b in data.items()},
                  negative=negatives(), fig5Samples=len(raw)//8, irisStages=14, served={})
    if args.exe:
        report.update(verify_executable(args.exe, files, data, raw))
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == '__main__':
    main()
