"""Parse launchers on .15 before any transport/setup/build actions."""
import ast,socket
from pathlib import Path
assert socket.gethostname().upper()=='AQUA3060'
p=Path(r'C:\Projects\nmsdk-axone-control')
for n in ('run-first-retained-main-build-227.py','observe-first-retained-main-build-227.py'):
 ast.parse((p/n).read_bytes(),filename=n)
print('two_launcher_syntax_checks_passed_no_models')
