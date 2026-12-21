"""Install the actual 2x Qt captures from study_checks.py BUILD LABEL --guide workspace workspace-en v0 v2 steps steps-en."""
from pathlib import Path
import argparse
import json
import shutil
import struct

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("captures",type=Path)
args=parser.parse_args()
guide=Path(__file__).resolve().parents[2]/"Bin/Help"
copies=[]
for lang,workspace,catalog,steps in [("ru","workspace","v0","steps"),("en","workspace-en","v2","steps-en")]:
    names={"spikes":"input","scale":"signals","structure":"section1","iterations":"section2",
           "recognition":"section3","initialStructure":"section4","threshold":"threshold","archive":"section5"}
    screens={name:(workspace,file) for name,file in names.items()}
    screens.update(catalog=(catalog,"publication"),steps=(steps,"stage"))
    for name,(job,file) in screens.items():
        folder=args.captures/job
        result=json.loads((folder/"result.json").read_bytes())
        if result["code"] or result["issues"] or result["screen"][2:4]!=[2,lang]:
            raise ValueError(f"Unverified capture {folder}")
        src=folder/(file+".png")
        with src.open("rb") as stream:
            width,height=struct.unpack(">II",stream.read(24)[16:])
        if width<2500 or height<1400:
            raise ValueError(f"Low resolution {src}")
        copies.append((src,guide/lang/"training"/(name+".png")))
for src,dest in copies:
    shutil.copyfile(src,dest)
print(len(copies),"guide screenshots installed")
