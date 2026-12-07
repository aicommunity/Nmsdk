from tl_remote_api_20261130 import *
s="from pathlib import Path\nimport json\nB=Path('/home/user/Nmsdk-experiments')\nprint(json.dumps(dict(volume_registry=(B/'resource-reservations-disk2tb.sqlite3').exists(),plot_path=Path('/home/user/.local/lib/python3.10/site-packages').is_dir())))\n"
print(remote('Jump12-paired-gallery-capability','12',s))
