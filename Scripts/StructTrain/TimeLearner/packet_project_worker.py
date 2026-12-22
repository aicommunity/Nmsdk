"""Run one ordinary Packet25 project in an exclusive directory. Linux workers only."""
import gzip
import hashlib
import json
import os
from pathlib import Path
import resource
import shutil
import subprocess
import time
import xml.etree.ElementTree as ET


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write(path, value):
    with path.open('x') as out:
        json.dump(value, out, sort_keys=True, allow_nan=False, separators=(',', ':'))


def properties(folder):
    node = ET.parse(folder / 'Parameters_00.xml').find('./Model/Components/Learner')
    return dict({e.tag: e.text or '' for e in node.find('Parameters')},
                component=node.attrib['Class'])


def prepare(folder, template, task):
    folder.mkdir()
    raw = folder / 'raw'
    raw.mkdir()
    edits = dict(PacketMode='1', IsNeedToTrain=str(int(task['train'])),
                 PacketTraceDirectory=str(raw.resolve()), PacketModel=task['model'])
    if task.get('export'):
        edits['PacketExportDirectory']=str(folder.resolve())
    if task.get('hold_request'):
        if not task['train'] or task['method'] != 'D':
            raise ValueError('external training mode requires a branch training job')
        edits['CalculateMode'] = '1'
    if task.get('robust'):
        edits['PacketRobustness'] = '1'
    if 'baseline' in task:
        edits['PacketBaseline'] = str(task['baseline'])
    if task.get('prefix_window'):
        if task['method']!='D' or task.get('baseline',0)!=0 or task['train']:
            raise ValueError('prefix diagnostic requires a fixed D-full model')
        edits['PacketPrefixWindow']='1'
    for key in ['Target', 'Calibration', 'Inputs']:
        edits['Packet' + key] = json.dumps(task[key.lower()], separators=(',', ':'))
    for filename in ['Model_00.xml', 'Parameters_00.xml']:
        tree = ET.parse(template / filename)
        props = tree.find('./Model/Components/Learner/Parameters')
        for key, value in edits.items():
            field = props.find(key)
            if field is None:
                kind = {'PacketRobustness': 'b', 'PacketBaseline': 'i', 'PacketPrefixWindow': 'b',
                        'CalculateMode': 'i'}.get(key, 'std::string')
                field = ET.SubElement(props, key, Type=kind,
                                      PType='257', IoType='17')
            field.text = value
        tree.write(folder / filename, encoding='utf-8')
    shutil.copyfile(template / 'Interface.xml', folder / 'Interface.xml')
    data = (template / 'Project.ini').read_text()
    data = data.replace(template.name, folder.name)
    data = data.replace('<ProjectAutoSaveFlag>0</ProjectAutoSaveFlag>',
                        '<ProjectAutoSaveFlag>0</ProjectAutoSaveFlag>\n'
                        '        <ProjectAutoSaveModelTimeInterval>12</ProjectAutoSaveModelTimeInterval>')
    (folder / 'Project.ini').write_text(data)
    write(folder / 'initial.json', properties(folder))


def run(folder, template, task_file, exe, loader, node):
    # NeuroModeler uses save.tmp in its working directory. Concurrent
    # projects must never share that file, even when the binary is shared.
    folder, exe = folder.resolve(), exe.resolve()
    job = json.loads(task_file.read_bytes())
    if sha(exe) != job['binary'] or node != job['node']:
        raise ValueError('worker or executable mismatch')
    prepare(folder, template, job)
    inputs = job['inputs']
    if isinstance(inputs, dict):
        if (job['train'] or inputs.get('version') != 2 or set(inputs) != {'version','windows'}
                or not isinstance(inputs['windows'], list) or not 1 <= len(inputs['windows']) <= 1024):
            raise ValueError('invalid physical inference request')
        inputs = inputs['windows']
    seconds = 77 if job['train'] else (len(inputs)*30001+1000)/20000
    if job['train'] and isinstance(job['calibration'],dict):
        spec = job['calibration']
        if (job['inputs'] or spec.get('version') not in (2,3) or spec.get('rule') not in ('exact','tolerant')
                or not isinstance(spec.get('rows'),list) or not 1 <= len(spec['rows']) <= 64):
            raise ValueError('invalid labelled training request')
        # Bound simulation time independently of the realised legal neighbour count.
        n = (9 if spec['rule']=='exact' else 17)+len(spec['rows'])+len(spec.get('training',[]))
        if spec['version']==3:
            if job['target']!=[] or job['model'] or len(spec['rows'])>32:
                raise ValueError('presentations must hide the assigned target')
            n = len(spec['rows'])
        seconds = (3*n*1600+1000)/20000
    args = [*loader, exe, '--config', folder / 'Project.ini', '--start-calc',
            '--calc-time', str(seconds), '--save-project', '--exit-after-calc']
    before = resource.getrusage(resource.RUSAGE_CHILDREN)
    started = time.time()
    with (folder / 'console.log').open('xb') as log:
        proc = subprocess.Popen(args, cwd=folder, stdout=log, stderr=subprocess.STDOUT)
        try:
            code = proc.wait(job['limit'])
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait()
            code = 'timeout'
    usage = resource.getrusage(resource.RUSAGE_CHILDREN)
    result = dict(task=sha(task_file), binary=sha(exe), node=node, pid=proc.pid, start=started,
                  wall=time.time()-started, cpu=usage.ru_utime+usage.ru_stime-before.ru_utime-before.ru_stime,
                  rss_kib=usage.ru_maxrss,
                  code=code, seconds=seconds, parameters=sha(folder / 'Parameters_00.xml'),
                  initial=sha(folder / 'initial.json'), raw=[])
    for path in (folder / 'raw').glob('*.raw'):
        result['raw'].append(dict(name=path.name, bytes=path.stat().st_size, sha=sha(path)))
        with path.open('rb') as src, gzip.open(str(path)+'.gz', 'xb', compresslevel=1) as out:
            shutil.copyfileobj(src, out)
    write(folder / 'usage.json', result)
