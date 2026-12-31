"""Build the acceptance driver from a configured Release Ninja tree (Windows)."""
import argparse
import sys
from pathlib import Path
import re
import shlex
import subprocess

root=Path(__file__).resolve().parents[2]
parser=argparse.ArgumentParser()
parser.add_argument("build",type=Path)
parser.add_argument("--historical",action="store_true")
parser.add_argument("--diagnostic",action="store_true")
parser.add_argument("--tag",default="",help="Append a label to build alongside a running baseline")
parser.add_argument("--gui",action="store_true")
parser.add_argument("--holdout",action="store_true")
parser.add_argument("--scenarios",action="store_true")
parser.add_argument("--layout", action="store_true")
forms = parser.add_mutually_exclusive_group()
forms.add_argument("--diagram", action="store_true")
forms.add_argument("--tools-help", action="store_true")
forms.add_argument("--other-tools-help", action="store_true")
parser.add_argument("--watch",action="store_true")
parser.add_argument("--lab",action="store_true")
parser.add_argument("--labbench",action="store_true")
args=parser.parse_args()
if args.other_tools_help: args.tools_help=True
if args.lab:args.gui=True
if args.watch: args.layout=True
if args.layout or args.diagram or args.tools_help: args.gui=True
if args.scenarios: args.gui=True
build=args.build.resolve()
exe="NeuroModeler" if args.gui else "NeuroModelerConsole"
target="StructuralGuiProbe" if args.gui else "StructuralSessionProbe"
if args.scenarios: target="ScenarioProbe"
if args.layout: target="GuiLayoutAudit"
if args.diagram: target="ProxyHelpTest"
if args.tools_help: target="OtherToolsHelpTest" if args.other_tools_help else "ToolsHelpTest"
if args.watch: target="WatchChannelChecks"
if args.lab:target="NeuronLabProbe"
if args.labbench:target="NeuronLabBench"
source=root/"App"/exe/"main.cpp"
text=source.read_text(encoding="utf-8-sig")
header=root/"Tests/Integration/GUI"/(target+".h")
if args.historical: target+="History"
if args.diagnostic: target+="Diagnostic"
if args.holdout: target+="Holdout"
if args.tag:
    assert args.tag.isalnum()
    target+=args.tag
if args.diagram or args.tools_help:
    name = 'ProxyHelpTest.cpp' if args.diagram else 'ToolsHelpTest.cpp'
    if args.other_tools_help: name='OtherToolsHelpTest.cpp'
    text=(root / 'Tests/Integration/ResearchPortal' / name).read_text(encoding='utf-8')
elif args.lab:
    text=text.replace("QProgressDialog* d(NULL);",f'#include "{header.as_posix()}"\nQProgressDialog* d(NULL);')
    text=text.replace("    const int result=a.exec();","    lab_test::after(controller);\n    const int result=a.exec();")
    text=text.replace("QCoreApplication::setAttribute(Qt::AA_EnableHighDpiScaling);","if(!qEnvironmentVariableIsSet(\"LAYOUT_FIXED_SCALE\"))QCoreApplication::setAttribute(Qt::AA_EnableHighDpiScaling);")
    text=text.replace('QApplication a(argc, argv);','QApplication a(argc, argv); a.setApplicationName("NeuronLabProbe-"+qEnvironmentVariable("LAB_JOB")); QSettings::setPath(QSettings::IniFormat,QSettings::UserScope,qEnvironmentVariable("NMSDK_LAB_HOME")); a.setProperty("uiTestIni",qEnvironmentVariable("NMSDK_LAB_HOME")+"/user.ini");')
elif args.scenarios:
    text=text.replace("QProgressDialog* d(NULL);",f'#include "{header.as_posix()}"\nQProgressDialog* d(NULL);')
    text=text.replace("    scenarios::ScenarioController controller;",'    a.setApplicationName("ScenarioProbe"+qEnvironmentVariable("STUDY_ID")); scenarios::ScenarioController controller;')
    text=text.replace('QCoreApplication::setAttribute(Qt::AA_EnableHighDpiScaling);','if(!qEnvironmentVariableIsSet("STUDY_JOB"))QCoreApplication::setAttribute(Qt::AA_EnableHighDpiScaling);')
    text=text.replace("    if(!controller.start(", "    scenario_test::before(controller,application);\n    if(!controller.start(")
    text=text.replace("    const int result=a.exec();","    scenario_test::after(controller,application);\n    const int result=a.exec();")
elif args.labbench:
    key=" if(parser.isSet(\"neuron-lab\"))return labworker::run(AppCore.application);"
    assert key in text
    text=text.replace('#include "NeuronLabWorker.h"',f'#include "NeuronLabWorker.h"\n#include "{header.as_posix()}"')
    text=text.replace(key," return labbench::run();")
elif args.gui:
    key="    const int result=a.exec();"
    assert text.count(key)==1
    text=text.replace(key,"    structural_test::schedule(*designerHost, AppCore.application);\n"+key)
    text=text.replace("QProgressDialog* d(NULL);",f'#include "{header.as_posix()}"\nQProgressDialog* d(NULL);')
else:
    key=" AppCore.PostInit();"
    assert text.count(key)==1
    text=f'#include "{header.as_posix()}"\n'+text.replace(key,key+'''
 if(qEnvironmentVariableIsSet("NMSDK_STRUCTURAL_PROBE"))
 {
    const int status=AppCore.application.GetProjectOpenFlag()?structural_test::probe():14;
    std::_Exit(status);
 }
''')
if args.gui and not args.diagram and not args.tools_help and not args.scenarios and not args.layout and not args.lab:
    text=text.replace('QApplication a(argc, argv);','QApplication a(argc, argv); a.setApplicationName("StructuralGuiProbe"); a.setProperty("uiTestIni",qEnvironmentVariable("NMSDK_GUI_OUT")+"/user.ini");')
if args.layout:
    text=text.replace("    scenarios::ScenarioController controller;",
        '    if(qEnvironmentVariableIsSet("NMSDK_DESIGN_CHECK")) application.SetConfigsMainPath(qEnvironmentVariable("LAYOUT_OUT").toStdString()+"/");\n    scenarios::ScenarioController controller;')
    # Exercise exact logical scale factors without multiplying by the host monitor DPI.
    # "mixed" samples retain native per-screen scaling in the unmodified startup path.
    text=text.replace("QCoreApplication::setAttribute(Qt::AA_EnableHighDpiScaling);",
        'if(!qEnvironmentVariableIsSet("LAYOUT_FIXED_SCALE")) QCoreApplication::setAttribute(Qt::AA_EnableHighDpiScaling);')
    text=text.replace('QApplication a(argc, argv);','QApplication a(argc, argv); a.setApplicationName("GuiLayoutAudit"); a.setProperty("uiTestIni",qEnvironmentVariable("LAYOUT_INI",qEnvironmentVariable("LAYOUT_OUT")+"/user.ini"));')
(build/(target+".cpp")).write_text(text,encoding="utf-8")
if sys.platform.startswith("linux") and (args.layout or args.lab or args.scenarios or args.diagram or args.tools_help) and (build / "Makefile").is_file():
    # Use the configured Qt 5/6 GUI objects. Replace only main, and never
    # run the deployment commands or link over the production executable.
    app = build / "App/NeuroModeler"
    objects = Path("CMakeFiles/NeuroModeler.dir")
    flags = []
    for line in (app / objects / "flags.make").read_text().splitlines():
        if line.startswith(("CXX_DEFINES =", "CXX_INCLUDES =", "CXX_FLAGS =")):
            flags.extend(shlex.split(line.split("=", 1)[1]))
    link = shlex.split((app / objects / "link.txt").read_text())
    main_object = str(objects / "main.cpp.o")
    if link.count(main_object) != 1 or link.count("-o") != 1 or not flags:
        raise SystemExit("Unexpected CMake flags or link command for the Designer")
    obj = build / (target + ".cpp.o")
    output = build / "runtime/Release" / target
    subprocess.run([link[0], *flags, "-I" + str(source.parent),
                    "-I" + str(root / "Libraries/Nmsdk-PulseLib"),
                    "-c", str(build / (target + ".cpp")), "-o", str(obj)], cwd=app, check=True)
    link[link.index("-o") + 1] = str(output)
    link[link.index(main_object)] = str(obj)
    subprocess.run(link, cwd=app, check=True)
    raise SystemExit
ninja=(build/"build.ninja").read_text(encoding="utf-8")
if sys.platform.startswith("linux") and (args.scenarios or args.lab or args.diagram or args.tools_help):
    # Single-configuration Ninja. Use the same objects, flags, Qt and Rdk libraries.
    # Do not execute the deployment rule from the production link.
    edges=[]
    for edge in ninja.split("\n\n"):
        if not re.search(r"^build (?:\S*/NeuroModeler\.dir/main\.cpp\.o|(?:\S*/)?NeuroModeler): ",edge,re.M):
            continue
        edge="build "+edge.split("\nbuild ")[-1].removeprefix("build ")
        edge=re.sub(r" \|\| [^\n]+","",edge)
        edge=re.sub(r"  (POST_BUILD|PRE_LINK) = .*",r"  \1 = :",edge)
        edge=edge.replace("  INCLUDES = ",f'  INCLUDES = -I"{source.parent}" -I"{root}/Libraries/Nmsdk-PulseLib" ')
        edge=edge.replace("main.cpp.o",target+".cpp.o")
        if "EXECUTABLE_LINKER" in edge:
            output=edge[6:edge.index(": ")]
            edge=edge.replace(output,"runtime/Release/"+target)
        else:
            edge=edge.replace(source.as_posix().replace(" ","$ "),target+".cpp")
            assert " "+target+".cpp" in edge,edge[:400]
        edges.append(edge)
    assert len(edges)==2,len(edges)
    (build/"runtime/Release").mkdir(exist_ok=True,parents=True)
    (build/"probe-cache"/target).mkdir(parents=True,exist_ok=True)
    path=build/(target+".ninja")
    path.write_text("builddir = probe-cache/"+target+"\ninclude CMakeFiles/rules.ninja\n"+"\n\n".join(edges)+"\n",encoding="utf-8")
    subprocess.run(["ninja","-f",path.name],cwd=build,check=True)
    raise SystemExit
edges=[e for e in ninja.split("\n\n") if re.search(r"^build (?:.*\\"+exe+r".dir\\main.cpp.obj|.*\\"+exe+r".exe): ",e,re.M)]
assert len(edges)==2,len(edges)
e="\n\n".join("build "+z.split("\nbuild ")[-1].removeprefix("build ") for z in edges)
e=re.sub(r" \|\| [^\n]+","",e)
e=re.sub(r"  POST_BUILD = .*","  POST_BUILD = cd .",e)
e=e.replace("  INCLUDES = ",f'  INCLUDES = -I"{source.parent}" -I"{root}/Libraries/Nmsdk-PulseLib" ')
# Custom deployment roots must not mix test executables into the release kit.
output = re.search(r"^build (\S*\\" + exe + r"\.exe): ", e, re.M).group(1)
(build/"runtime/Release").mkdir(exist_ok=True,parents=True)
e=e.replace(output, "runtime\\Release\\"+target+".exe")
e=e.replace(exe+".exe",target+".exe").replace("main.cpp.obj",target+".cpp.obj")
# MSVC produces an import library (.lib/.exp), a PDB and a response file
# per target. Sharing any of these with the application or another probe
# can link the wrong driver, even when the executable names differ.
for suffix in (".lib", ".pdb", ".rsp"):
    e=e.replace(exe+suffix,target+suffix)
e=e.replace(str(source).replace(":","$:"),target+".cpp")
assert " "+target+".cpp" in e
path=build/(target+".ninja")
# Keep Ninja's dependency log for the full build out of the two-edge probe.
(build/"probe-cache"/target).mkdir(parents=True,exist_ok=True)
path.write_text("builddir = probe-cache/"+target+"\ninclude CMakeFiles/rules.ninja\n"+e+"\n",encoding="utf-8")
subprocess.run(["ninja","-f",path.name],cwd=build,check=True)
