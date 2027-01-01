"""Positive and negative Lite HTTPS controls. Local CA, loopback and no trust-store changes."""
import argparse
import contextlib
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import http.client
import json
import os
from pathlib import Path
import ssl
import subprocess
import sys
import tempfile
import threading
from urllib.parse import urlsplit


def require(ok, label):
    if not ok:
        raise RuntimeError(label)


def digest(file):
    h=hashlib.sha256()
    with Path(file).open("rb") as stream:
        for chunk in iter(lambda:stream.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def write(path, text):
    path.write_text(text, encoding="utf-8", newline="\n")


def identity(home, openssl):
    # No key, certificate or configuration file leaves the private work area.
    cfg = home/"req.cnf"
    write(cfg, """[req]
distinguished_name=subject
prompt=no
[subject]
CN=Local
[root]
basicConstraints=critical,CA:TRUE,pathlen:1
keyUsage=critical,keyCertSign,cRLSign
subjectKeyIdentifier=hash
[issuer]
basicConstraints=critical,CA:TRUE,pathlen:0
keyUsage=critical,keyCertSign,cRLSign
subjectKeyIdentifier=hash
authorityKeyIdentifier=keyid
""" + "".join(f"""
[{name}]
basicConstraints=critical,CA:FALSE
keyUsage=critical,digitalSignature
extendedKeyUsage=serverAuth
subjectAltName=IP:{address}
subjectKeyIdentifier=hash
authorityKeyIdentifier=keyid
""" for name,address in [("valid","127.0.0.1"),("other","127.0.0.2")]))
    def call(*args):
        p=subprocess.run([openssl,*args], cwd=home, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         env=dict(os.environ,OPENSSL_CONF=str(cfg)),timeout=15)
        require(not p.returncode,"could not create ephemeral certificates")
    for n,name in enumerate(("root","issuer","valid","other"),1):
        call("req","-new","-newkey","ec","-pkeyopt","ec_paramgen_curve:prime256v1",
             "-nodes","-sha256","-keyout",name+".key","-subj","/CN=Local-"+name,"-out",name+".csr")
        ca="root" if name=="issuer" else "issuer"
        sign=["-signkey","root.key"] if name=="root" else ["-CA",ca+".pem","-CAkey",ca+".key"]
        call("x509","-req","-in",name+".csr",*sign,"-sha256","-set_serial",str(n),"-days","1",
             "-extfile","req.cnf","-extensions",name,"-out",name+".pem")
        if name in ("valid","other"):
            (home/(name+"-chain.pem")).write_bytes((home/(name+".pem")).read_bytes()+
                                                    (home/"issuer.pem").read_bytes())
    # Only the child setup process receives this path. All TLS checks stay enabled.
    write(home/"tls.cnf", """openssl_conf = application
config_diagnostics = 1
[application]
ssl_conf = profiles
[profiles]
system_default = local
[local]
VerifyCAFile = "$ENV::NM_TEST_CA"
""")


@contextlib.contextmanager
def serve(home, leaf, kind, files):
    received=[]
    class Loopback(ThreadingHTTPServer):
        daemon_threads=False
        def get_request(self):
            peer, address=super().get_request()
            peer.settimeout(8)
            return peer,address

    class Handler(BaseHTTPRequestHandler):
        def log_message(self,*args):
            pass

        def do_GET(self):
            key=self.path.lstrip("/")
            received.append(dict(path=key,tls=self.connection.version()))
            if key not in files:
                self.send_error(404)
                return
            data=files[key].read_bytes()
            if kind=="corrupt":
                data=data[:-1]+bytes([data[-1]^1])
            self.send_response(200)
            self.send_header("Content-Length",str(len(data)+int(kind=="length")))
            self.end_headers()
            try:
                self.wfile.write(data)
            except (BrokenPipeError,ConnectionResetError,ConnectionAbortedError,ssl.SSLError):
                pass

    tls=ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    chain=leaf+(".pem" if kind=="missingIssuer" else "-chain.pem")
    tls.load_cert_chain(home/chain,home/(leaf+".key"))
    with Loopback(("127.0.0.1",0),Handler) as server:
        server.socket=tls.wrap_socket(server.socket,server_side=True)
        thread=threading.Thread(target=server.serve_forever,args=(.05,))
        thread.start()
        try:
            yield f"https://127.0.0.1:{server.server_port}/",received
        finally:
            server.shutdown()
            thread.join()


def transport_environment(home, mode):
    env=os.environ.copy()
    for name in ("OPENSSL_CONF","SSL_CERT_DIR","SSL_CERT_FILE","CURL_CA_BUNDLE","NM_TEST_CA","NMSDK_TEST_ROOT_CA"):
        env.pop(name,None)
    cert=str(home/"root.pem")
    if mode=="roots":
        env.update(SSL_CERT_FILE=cert,CURL_CA_BUNDLE=cert)
    elif mode=="profile":
        env.update(OPENSSL_CONF=str(home/"tls.cnf"),NM_TEST_CA=cert)
    elif mode=="explicit":
        env.update(NMSDK_TEST_ROOT_CA=cert)
    return env


def run_trial(args, home, target, make):
    # A fixture keys the locally generated layout. For a real bundle the caller
    # supplies a separately approved digest and a checked executable and media.
    if args.approved:
        lite,full,pin=args.lite,args.full,args.approved
    else:
        pin=make(home/"01",target,args.setup)
        lite,full=home/"01"/"Lite",home/"01"/"Full"
    require(digest(lite/"layout.json")==pin==digest(full/"layout.json"),"unexpected layout")
    layout=json.loads((lite/"layout.json").read_bytes())
    require(layout["target"]==target,"wrong target")
    require(digest(args.setup)==layout["setup"]["sha256"]==digest(lite/args.setup.name),
            "different setup image")
    files={"payload/"+part+".zip":full/"payload"/(part+".zip") for part in ("base","developer")}
    for part in ("base","developer"):
        expected=layout["parts"][part]
        file=files["payload/"+part+".zip"]
        require(digest(file)==expected["sha256"] and file.stat().st_size==expected["size"],"unexpected source part")
    identity(home,args.openssl)
    scratch=home/"scratch"
    scratch.mkdir(mode=0o700)
    install=home/"Program"
    sentinel=home/"Note"
    sentinel.write_bytes(b"untouched")
    good="payload/base.zip"
    addon="payload/developer.zip"
    reports=[]
    def invoke(case,mode,operation="verify",leaf="valid",expected=None,partial=False):
        with serve(home,leaf,case,files) as (url,received):
            command=[args.setup,operation,"--mode","lite","--medium",lite,"--target",target,
                     "--approved",pin,"--origin",pin+"="+url,"--scratch",scratch,"--yes","--json"]
            if operation=="verify":
                if not partial:
                    command+=["--verify-developer"]
            else:
                command+=["--root",install]
            result=subprocess.run(command,cwd=home,capture_output=True,encoding="utf-8",
                                  env=transport_environment(home,mode),timeout=120,
                                  creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        data=json.loads(result.stdout)
        channels=[json.loads(line) for line in result.stderr.splitlines() if line.startswith("{")]
        verified=[e["package"] for e in channels if e["phase"]=="verified"]
        requests=[r["path"] for r in received]
        require(all(r["tls"] in ("TLSv1.2","TLSv1.3") for r in received),"no TLS")
        item=dict(test=case,clientTrust=mode,operation=operation,code=result.returncode,requests=received,
                  verified=verified,error=data.get("error",""))
        if result.returncode:
            item["message"]=data["message"]
        reports.append(item)
        print(json.dumps(item,sort_keys=True),flush=True)
        require(not list(scratch.iterdir()),"scratch residue")
        if expected is not None:
            require(result.returncode==expected,case+" unexpected return code")
        if result.returncode==0:
            needed=[good,addon] if operation=="verify" and not partial else [addon] if operation=="developer" else [good]
            require(requests==needed==verified and data["ok"] and data["pin"]==pin,case+" wrong verified parts")
            require(data["downloadBytes"]==sum(files[key].stat().st_size for key in needed),"wrong byte count")
        elif result.returncode==69:
            require(not data["ok"] and data["error"]=="unavailable" and not received and not verified,
                    case+" connection should have failed before HTTP")
        elif result.returncode==65:
            require(not data["ok"] and data["error"]=="changed" and requests==[good] and not verified,
                    case+" invalid rejection")
            reason="размер" if case=="length" else "SHA-256"
            require(reason in data["message"],case+" wrong refusal")
        else:
            raise RuntimeError(case+" unexpected client response")
        return result.returncode

    # Check that the generated server chain is functional independently of the setup.
    with serve(home,"valid","reference",files) as (url,received):
        context=ssl.create_default_context(cafile=str(home/"root.pem"))
        require(context.check_hostname and context.verify_mode==ssl.CERT_REQUIRED,"reference TLS policy")
        client=http.client.HTTPSConnection("127.0.0.1",urlsplit(url).port,context=context,timeout=20)
        try:
            client.request("GET","/"+good)
            response=client.getresponse()
            require(response.status==200 and hashlib.sha256(response.read()).hexdigest()==digest(files[good]),
                    "invalid reference response")
        finally:
            client.close()
    require(len(received)==1,"reference request count")
    invoke("before","none",expected=69)
    selected=None
    for mode in (("explicit",) if args.test_ca else ("roots","profile")):
        if invoke("positive",mode)==0:
            selected=mode
            break
    if selected:
        invoke("wrongName",selected,leaf="other",expected=69)
        invoke("missingIssuer",selected,expected=69)
        for case in ("length","corrupt"):
            invoke(case,selected,operation="install",expected=65)
            require(not install.exists(),"invalid archive installed")
        invoke("install",selected,operation="install",expected=0)
        invoke("developer",selected,operation="developer",expected=0)
        check=subprocess.run([args.setup,"check","--target",target,"--approved",pin,"--root",install,"--json"],
                             cwd=home,capture_output=True,encoding="utf-8",timeout=120,
                             creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
        require(check.returncode==0 and json.loads(check.stdout)["developer"],"installed tree did not verify")
    invoke("after","none",expected=69)
    require(sentinel.read_bytes()==b"untouched" and not list(scratch.iterdir()),"unrelated data")
    return dict(target=target,setupSha256=digest(args.setup),layoutSha256=pin,clientTrust=selected,
                referenceClientVerified=True,positiveVerified=bool(selected),testCertificateInstalled=False,
                binary="explicit-test-ca" if args.test_ca else "unchanged",
                testData=not bool(args.approved),results=reports)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("layout","setup","openssl","work","report","lite","full"):
        parser.add_argument("--"+key,type=lambda x:Path(x).resolve(),required=key in ("setup","openssl","work"))
    parser.add_argument("--target",choices=("win-x64-qt5","linux-x64-qt5","linux-x64-qt6"))
    parser.add_argument("--approved")
    parser.add_argument("--test-ca",action="store_true",help="Linux dedicated test binary only")
    args=parser.parse_args()
    require(not args.test_ca or sys.platform.startswith("linux"),"Linux only")
    require(not args.report or not args.report.exists(),"choose a new report")
    if args.approved:
        require(args.lite and args.full and args.target,"expected --lite --full --target --approved")
        make=None
        targets=[args.target]
    else:
        require(args.layout and not args.target and not args.lite and not args.full,"expected --layout")
        sys.path.insert(0,str(Path(__file__).parent))
        from setup import medium
        sys.path.insert(0,str(args.layout))
        import layout
        make=lambda home,target,tool:medium(home,1,layout,target,tool)
        targets=["win-x64-qt5"] if sys.platform=="win32" else ["linux-x64-qt5","linux-x64-qt6"]
    records=[]
    for target in targets:
        with tempfile.TemporaryDirectory(prefix="tls-",dir=args.work) as tmp:
            records.append(run_trial(args,Path(tmp),target,make))
    passed=all(d["positiveVerified"] for d in records)
    report=dict(status="passed" if passed else "no-isolated-trust",tests=records)
    if args.report:
        with args.report.open("x",encoding="utf-8",newline="\n") as f:
            json.dump(report,f,indent=2,sort_keys=True)
            f.write("\n")
    else:
        print(json.dumps(report,sort_keys=True))
    print(report["status"])
    return 0 if passed else 1 if args.test_ca else 77


if __name__=="__main__":
    sys.exit(main())
