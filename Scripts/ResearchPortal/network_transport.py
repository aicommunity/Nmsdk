"""Short-lived certificates for integration tests only. No local trust store changes."""
import argparse
import hashlib
from pathlib import Path
import ssl
import subprocess
from tempfile import TemporaryDirectory


def provision(openssl, folder, address="127.0.0.1"):
    def issue(*args):
        process = subprocess.run([openssl, *args], cwd=folder, stdin=subprocess.DEVNULL,
                                 capture_output=True, timeout=15)
        if process.returncode:
            raise RuntimeError(process.stderr.decode("utf-8", "replace"))

    for name in ("ca", "foreign-ca"):
        issue("req", "-new", "-x509", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1",
              "-nodes", "-days", "1", "-subj", f"/CN=Test-{name}", "-keyout", name+".key", "-out", name+".pem",
              "-addext", "basicConstraints=critical,CA:TRUE", "-addext", "keyUsage=critical,keyCertSign,cRLSign")
    pins = {}
    for number, name in enumerate(("server", "other", "member", "colleague", "unknown", "foreign"), 1):
        issuer = "foreign-ca" if name == "foreign" else "ca"
        issue("req", "-new", "-newkey", "ec", "-pkeyopt", "ec_paramgen_curve:prime256v1", "-nodes",
              "-subj", f"/CN=Test-{name}", "-keyout", name+".key", "-out", name+".csr")
        flags = ["basicConstraints=critical,CA:FALSE", "keyUsage=critical,digitalSignature"]
        if name in ("server", "other"):
            ip = address if name == "server" else "192.0.2.1"
            flags += ["extendedKeyUsage=serverAuth", "subjectAltName=IP:"+ip]
        else:
            flags += ["extendedKeyUsage=clientAuth"]
        (folder/"usage.cnf").write_text("\n".join(flags)+"\n", encoding="ascii")
        issue("x509", "-req", "-in", name+".csr", "-days", "1", "-CA", issuer+".pem", "-CAkey", issuer+".key",
              "-set_serial", str(number), "-extfile", "usage.cnf", "-out", name+".pem")
        der = ssl.PEM_cert_to_DER_cert((folder/(name+".pem")).read_text(encoding="ascii"))
        pins[name] = hashlib.sha256(der).hexdigest()
    return pins


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--openssl", required=True, type=Path)
    parser.add_argument("--test", required=True, type=Path)
    args = parser.parse_args()
    with TemporaryDirectory(prefix="nm-tls-") as directory:
        ids = provision(args.openssl.resolve(strict=True), Path(directory))
        subprocess.run([args.test.resolve(strict=True), directory, ids["server"], ids["member"], ids["other"]],
                       stdin=subprocess.DEVNULL, check=True, timeout=60)
