"""Loopback acceptance of the Developer-only Example01 service and its real console."""

import argparse
from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import time
from uuid import uuid4

from network_transport import provision

NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)
SERVER = "127.0.0.1"
PULSES = {2,3,4,10,11,12,18,19,20}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    return path


def identity(root, name):
    return dict(authority=str(root/'ca.pem'), certificate=str(root/f'{name}.pem'), key=str(root/f'{name}.key'))


def canonical(data):
    return json.dumps(data, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode()


def digest(file):
    return sha256(file.read_bytes()).hexdigest()


@contextmanager
def serve(base, binary, console, config, workspace, env):
    cmd = [binary, '--serve', '--config', config, '--workspace', workspace, '--console', console]
    with (base/'service.log').open('wb') as log:
        proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
                                cwd=base, creationflags=NO_WINDOW, env=env)
        try:
            until = time.monotonic() + 15
            while time.monotonic() < until and proc.poll() is None:
                rows = (base/'service.log').read_bytes().splitlines()
                ready = [row for row in rows if row.startswith(b'READY ')]
                if ready:
                    port = int(ready[0].split()[1])
                    require(1 <= port <= 65535, 'no assigned port')
                    yield port
                    return
                time.sleep(.04)
            raise RuntimeError(f'No service readiness, exit {proc.poll()}')
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=10)


def exercise(args, root):
    cert = root/'tls'
    cert.mkdir()
    pins = provision(args.openssl, cert)
    settings = write(root/'server.json', dict(
        version=1, identity=identity(cert, 'server'), address=SERVER, port=0, machine="31",
        members=[dict(member="151", certificateSha256=pins['member'])]))
    baseline = json.loads(args.reference.read_bytes())
    require(set(baseline['samples']) == {'designer','console','save'}, 'need a completed local roundtrip')
    expected = [[k,k*1000,.75 if k in PULSES else 0] for k in range(24)]
    require(all(v==[row[2] for row in expected] for v in baseline['samples'].values()), 'local signal mismatch')
    names = ('project.ini','Model_00.xml','Parameters_00.xml','Interface.xml','README.md')
    require(baseline['inputs'] == {name:digest(args.project/name) for name in names},
            'local project no longer matches the reference')
    fingerprint = sha256(canonical({name:sha256((args.project/name).read_bytes().replace(b'\r\n',b'\n')).hexdigest()
                                    for name in names})).hexdigest()
    summary = {}
    for case, console, error in (('developer',args.console,None),('standard',args.standard,'missing_component'),
                                  ('timeout',args.slow,'console_timeout'),
                                  ('timeout_run',args.slow_run,'console_timeout')):
        job=root/case
        workspace=job/'workspace'
        workspace.mkdir(parents=True)
        env=os.environ.copy()
        for key in ('HOME','USERPROFILE','APPDATA','LOCALAPPDATA','TEMP','TMP','TMPDIR',
                    'XDG_CONFIG_HOME','XDG_DATA_HOME','XDG_CACHE_HOME'):
            env[key]=str(job)
        command=str(uuid4())
        engine=digest(console)
        session=dict(id='course',title='Developer',machine='31',member='151',
                     engineSha256=engine,address=SERVER,certificateSha256=pins['server'])
        index=0

        def send(mode, **changes):
            nonlocal index
            index+=1
            client=write(job/'client.json',dict(version=1,identity=identity(cert,'member'),
                                                servers=[dict(session,port=port) | changes]))
            output=job/f'report{index:02}.json'
            p=subprocess.run([args.compute,mode,'--server','course','--config',client,
                              '--command',command,'--out',output],env=env,cwd=job,timeout=23,
                             stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                             creationflags=NO_WINDOW)
            require(p.returncode in (0,1) and output.is_file(),
                    f'{case} client {mode} exited {p.returncode}: {p.stdout[-300:]!r}')
            data=json.loads(output.read_bytes())
            require(data['command']==command and data['version']==1 and data['ok']==(p.returncode==0),
                    'wrong receipt address or exit status')
            return data

        with serve(job,args.compute,console,settings,workspace,env) as port:
            require(send('--status')['error']=='unknown_command','status started an unknown calculation')
            require(send('--run',engineSha256='f'*64)['error']=='engine_changed','wrong executable')
            require(send('--run',member='152')['error']=='wrong_recipient','wrong member')
            require(send('--run',machine='34')['error']=='wrong_recipient','wrong machine')
            require(not list(workspace.glob('pulse-*')),'invalid request reserved a run')
            start=time.monotonic()
            result=send('--run')
            duration=time.monotonic()-start
            if error is None:
                require(result['ok'] and result['member']=='151' and result['machine']=='31' and
                        result['projectSha256']==fingerprint and result['engineSha256']==engine and
                        result['parameters']==dict(StartTick=2,WidthTicks=3,PeriodTicks=8,Amplitude=.75) and
                        result['hz']==1000 and result['ticks']==24 and result['samples']==expected and
                        result['traceSha256']==sha256(canonical(expected)).hexdigest(),f'signal mismatch: {result}')
            else:
                require(not result['ok'] and result['error']==error,f'{case}: {result}')
                if case=='standard':
                    require(result['missing']=='NCoursePulse','missing class name')
                else:
                    require(10 <= duration < 15,'console did not time out within the transport budget')
            folder=workspace/('pulse-'+command)
            receipt=folder/'receipt.json'
            stamp=receipt.stat().st_mtime_ns
            require(send('--status')==result and send('--run')==result,'incorrect redelivery')
            require(receipt.stat().st_mtime_ns==stamp,'duplicate submission overwrote the receipt')
            require(set(p.name for p in folder.iterdir())=={'request.json','receipt.json'},'private run not closed')
            require(len(list(workspace.glob('pulse-*')))==1, 'duplicate calculation')
        with serve(job,args.compute,console,settings,workspace,env) as port:
            require(send('--status')==result and send('--run')==result and receipt.stat().st_mtime_ns==stamp,
                    'wrong replay after restart')
            if case=='developer':
                saved=receipt.read_bytes()
                changed=json.loads(saved)
                changed['samples'][5][2]=.75
                changed['traceSha256']=sha256(canonical(changed['samples'])).hexdigest()
                receipt.write_bytes(canonical(changed))
                require(send('--run')['error']=='outcome_unknown','accepted modified samples')
                require(receipt.read_bytes()==canonical(changed),'rewrote an existing receipt')
                receipt.write_bytes(saved)
        require(digest(console)==engine,'modified the selected console')
        summary[case]={'seconds':round(duration,3),'receipt':result,'restart':True,
                       'same_command':True,'refused_wrong_recipient':True,'refused_wrong_engine':True}
    return summary


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('compute','console','standard','slow','slow-run','reference','openssl'):
        parser.add_argument('--'+name,required=True,type=lambda p:Path(p).resolve(strict=True))
    parser.add_argument('--project',type=Path,default=Path(__file__).resolve().parents[2]/'Developer/PulseExample/Example01')
    parser.add_argument('--out',type=Path,required=True,help='new JSON summary, no certificates')
    args=parser.parse_args()
    require(args.out.parent.is_dir() and not args.out.exists(),'supply a new report name in an existing folder')
    with TemporaryDirectory(prefix='course-') as name:
        result=exercise(args,Path(name).resolve())
    with args.out.open('x',encoding='utf-8') as f:
        f.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('Developer Example01, missing class, timeout and reload passed on loopback')
