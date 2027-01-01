"""Only localhost. No installed product, system changes or trusted test certificate."""
import argparse
from collections import Counter
import contextlib
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import shutil
import ssl
import subprocess
import sys
import tempfile
import threading
import zipfile


def require(ok, message):
    if not ok:
        raise ValueError(message)


def build_sample(home, layout, target):
    qt = {"win-x64-qt5":"5.15.2","linux-x64-qt5":"5.15.3","linux-x64-qt6":"6.2.4"}[target]
    ext = ".exe" if target.startswith("win") else ""
    src = home/"material"
    plan = dict(target=target, version="1.0.1", qt=qt, files={})
    for part, file, data, executable in [
        ("bootstrap","NeuroModelerSetup"+ext,b"NOT EXECUTABLE",True),
        ("base","Bin/Sample"+ext,b"INERT TEST DATA",True),
        ("base","Bin/Example/input.dat",bytes(range(256))*1024,False),
        ("developer","Developer/Example.h",b"// fixture\n",False),
    ]:
        dest=src/file
        dest.parent.mkdir(parents=True,exist_ok=True)
        dest.write_bytes(data)
        plan["files"][file]=dict(root="input",part=part,path=file,executable=executable,
                                 size=len(data),sha256=layout.digest(data))
    result=layout.create(plan,{"input":src},home/"generated")
    with zipfile.ZipFile(home/"generated/Lite.zip") as archive:
        archive.extractall(home/"Lite")
    keys=("payload/base.zip","payload/developer.zip")
    with zipfile.ZipFile(home/"generated/Full.zip") as archive:
        payload={key:archive.read(key) for key in keys}
    return result["layoutSha256"],payload


@contextlib.contextmanager
def local_server(handler, tls=None):
    class Service(ThreadingHTTPServer):
        daemon_threads=False
        def get_request(self):
            peer, address = super().get_request()
            peer.settimeout(8)
            return peer,address

    with Service(("127.0.0.1",0),handler) as server:
        if tls:
            server.socket=tls.wrap_socket(server.socket,server_side=True)
        runner=threading.Thread(target=server.serve_forever,args=(.05,))
        runner.start()
        try:
            yield ("https" if tls else "http")+"://127.0.0.1:"+str(server.server_port)+"/"
        finally:
            server.shutdown()
            runner.join()


def test(home, layout, target, args):
    pin, data=build_sample(home,layout,target)
    (home/"scratch").mkdir(mode=0o700)
    (home/"private").mkdir(mode=0o700)
    sentinel=home/"private/Пользовательские данные"
    sentinel.write_bytes(b"preserve")
    calls=Counter()
    lock=threading.Lock()
    cut=65536+137
    offsets={"double-range":[0,cut,cut+4097],"transient-range":[0,cut,cut],
             "cancel-before":[0,0],"cancel-during":[0,cut,0]}
    observed={name:[] for name in offsets}

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            with lock:
                calls[self.path]+=1
                attempt=calls[self.path]
            name, _, key=self.path[1:].partition("/")
            if key not in data:
                self.send_error(404)
                return
            body=data[key]
            if name in offsets:
                tag='"local-etag"'
                observed[name].append((self.headers.get("Range"),self.headers.get("If-Range")))
                start=offsets[name][attempt-1]
                if name=="transient-range" and attempt==2:
                    self.send_response(503)
                    self.send_header("Content-Length","0")
                    self.end_headers()
                    return
                self.send_response(206 if start else 200)
                self.send_header("ETag",tag)
                self.send_header("Content-Length",str(len(body)-start))
                if start:
                    self.send_header("Content-Range",f"bytes {start}-{len(body)-1}/{len(body)}")
                self.end_headers()
                stop=cut if attempt==1 else cut+4097 if name=="double-range" and attempt==2 else len(body)
                try:
                    self.wfile.write(body[start:stop])
                except OSError:
                    pass  # The user may have cancelled the new response.
                self.close_connection=True
                return
            if name in ("denied","redirect") or (name=="transient" and attempt==1):
                self.send_response({"denied":404,"redirect":302,"transient":503}[name])
                if name=="redirect":
                    self.send_header("Location","/unexpected/payload/base.zip")
                self.send_header("Content-Length","0")
                self.end_headers()
                return
            if name in ("mismatch","corrupt"):
                body=body[:-1]+bytes([body[-1]^1])
            self.send_response(200)
            if name in ("chunked","extra"):
                self.send_header("Transfer-Encoding","chunked")
            else:
                self.send_header("Content-Length",str(len(body)+int(name=="wrong-length")))
            self.end_headers()
            try:
                if name=="exhausted" or (name=="interrupt" and attempt==1):
                    self.wfile.write(body[:len(body)//3])
                    self.close_connection=True
                elif name in ("chunked","extra"):
                    if name=="extra":
                        body+=b"x"
                    self.wfile.write(f"{len(body):X}\r\n".encode()+body+b"\r\n0\r\n\r\n")
                else:
                    self.wfile.write(body)
            except (BrokenPipeError, ConnectionResetError,ConnectionAbortedError):
                pass  # The client may have cancelled already.

    with contextlib.ExitStack() as stack:
        root=stack.enter_context(local_server(Handler))
        https="-"
        if args.openssl:
            # Ephemeral, localhost only. Deliberately not trusted or installed.
            subprocess.run([args.openssl,"req","-x509","-newkey","ec","-pkeyopt","ec_paramgen_curve:prime256v1",
                            "-nodes","-days","1","-subj","/CN=localhost","-addext","subjectAltName=IP:127.0.0.1",
                            "-keyout","test.key","-out","test.crt"],cwd=home,check=True,
                           timeout=15,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
            ctx=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            ctx.load_cert_chain(home/"test.crt",home/"test.key")
            https=stack.enter_context(local_server(Handler,ctx))
        for binary,expected in [(args.production,"PASS production guard"),(args.local,"PASS Lite delivery")]:
            result=subprocess.run([binary.resolve(),target,pin,root,https],cwd=home,timeout=60,
                                  stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            output=result.stdout.decode("utf8",errors="replace")
            print(output,end="",flush=True)
            require(result.returncode==0 and expected in output, f"{target} {binary.name}: {result.returncode}")
            if binary==args.production:
                require(not calls,"production used plain HTTP or accepted an untrusted certificate")

    reference=Counter({
        "/"+case+"/payload/base.zip":2 if case in {"interrupt","manual","transient","exhausted"} else 1
        for case in ("interrupt","manual","mismatch","wrong-length","extra","redirect","denied",
                     "exhausted","chunked","transient","cache")
    })
    reference.update("/"+case+"/payload/developer.zip" for case in ("corrupt","addon","cache"))
    for name,positions in offsets.items():
        reference["/"+name+"/payload/base.zip"]=len(positions)
        expected=[(f"bytes={n}-",'"local-etag"') if n else (None,None) for n in positions]
        require(observed[name]==expected,(name,observed[name],expected))
    require(calls==reference,(calls,reference))
    require(sentinel.read_bytes()==b"preserve" and not list((home/"scratch").iterdir()),"workspace changed")
    require(pin==hashlib.sha256((home/"Lite/layout.json").read_bytes()).hexdigest(),"medium changed")
    return dict(target=target,layout=pin,requests=sum(calls.values()),paths=dict(calls),
                trustedTestCertificate=False,untrustedTLS=bool(args.openssl),preserved=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("layout","work","production","local"):
        parser.add_argument("--"+key,type=Path,required=True)
    parser.add_argument("--openssl",default=shutil.which("openssl"))
    args=parser.parse_args()
    sys.path.insert(0,str(args.layout.resolve()))
    import layout

    targets=("win-x64-qt5",) if sys.platform=="win32" else ("linux-x64-qt5","linux-x64-qt6")
    for target in targets:
        with tempfile.TemporaryDirectory(prefix="lite-",dir=args.work.resolve()) as tmp:
            report=test(Path(tmp),layout,target,args)
            print(json.dumps(report,sort_keys=True),flush=True)
