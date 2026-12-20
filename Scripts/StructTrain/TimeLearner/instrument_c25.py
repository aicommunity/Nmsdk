"""Instrument the archived C++ copy of the nominal dendritic constructor."""
from pathlib import Path
import sys
root=Path(sys.argv[1])
file=root/'PacketBaselines.h'
src=file.read_text(encoding="utf-8")
name="inline Model structuralD(Packet t) {"
cut="    // Up to three strict improvements over single neighbouring edits."
assert src.count(name)==src.count(cut)==1
initial=src[src.index(name):src.index(cut)].replace("structuralD","initialStructuralD")
file.write_text(src.replace(name, initial+"    return m;\n}\n"+name),encoding="utf-8")
