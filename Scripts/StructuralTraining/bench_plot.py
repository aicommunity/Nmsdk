"""From a VS x64 tools prompt, compare Qt 5 plot redraw times against a revision."""
from pathlib import Path
import argparse
import os
import subprocess
import statistics
import json

root = Path(__file__).resolve().parents[2]
pulse = root/'Libraries/Nmsdk-PulseLib'
gui = Path('GUI/Qt/StructuralTraining')
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('out',type=Path)
parser.add_argument('--ref', default='acee66fc60')
parser.add_argument('--qt', type=Path, default=Path(os.environ.get('QT_ROOT','C:/Qt/5.15.2/msvc2019_64')))
args = parser.parse_args()
out = args.out.resolve()
orig = out/'original'
orig.mkdir(exist_ok=True,parents=True)
for name in ('TrainingPlot.h','TrainingPlot.cpp'):
    (orig/name).write_bytes(subprocess.check_output(['git','show',args.ref+':'+(gui/name).as_posix()],cwd=pulse))
inc = args.qt/'include'
env = dict(os.environ,PATH=str(args.qt/'bin')+os.pathsep+os.environ['PATH'],
           QT_QPA_PLATFORM='offscreen',QT_PLUGIN_PATH=str(args.qt/'plugins'))
data = {}
for key,source in [('before',orig), ('after',pulse/gui)]:
    exe = out/(key+'.exe')
    subprocess.run(['cl','/nologo','/std:c++17','/MD','/O2','/EHsc','/utf-8',
                    '/I'+str(source), '/I'+str(pulse/gui), '/I'+str(inc),
                    *['/I'+str(inc/f) for f in ('QtWidgets','QtCore','QtGui')],
                    root/'Tests/Integration/GUI/TrainingPlotBenchmark.cpp',source/'TrainingPlot.cpp',
                    '/Fe:'+str(exe),'/link','/LIBPATH:'+str(args.qt/'lib'),
                    'Qt5Widgets.lib','Qt5Gui.lib','Qt5Core.lib'],cwd=out,check=True)
    data[key]=[]
for order in [('before','after'),('after','before')]:
    for key in order:
        records=subprocess.check_output([out/(key+'.exe')],env=env,cwd=out,text=True)
        data[key].extend([list(map(float,row.split(','))) for row in records.splitlines()])
for key,rows in data.items():
    print(key,'cursor ms, update ms:',[statistics.median(c) for c in zip(*rows)])
(out/'times.json').write_text(json.dumps(data,indent=2)+'\n',encoding='utf-8')
