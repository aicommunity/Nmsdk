from pathlib import Path
import os,ast
T=Path(os.environ['TEMP']).resolve();p=T/'tl-dispatch-core12-reader-receipt-publication-20261203.py';s=p.read_text('utf-8-sig');s=s.replace("job='m40-core12-reader-receipt-20261203'","job='m40-core12-reader-receipt-20261203-r2'")
old="B/'resource-reservations-Data2-gallery-volume-20261201.sqlite3'";assert s.count(old)==1;s=s.replace(old,"B/'Data2-gallery-volume-20261201.sqlite3'");ast.parse(s);p.write_text(s,'utf8')
