"""Build an acceptance driver from a configured Release tree (Windows or Linux)."""
import argparse
import json
import os
import shutil
import sys
from pathlib import Path
import re
import shlex
import subprocess
import tempfile


def private_process(binary, arguments, timeout=60):
    """Keep the application's runtime files and settings out of the installation."""
    with tempfile.TemporaryDirectory(prefix="nm-designer-") as directory:
        profile = Path(directory).resolve()
        exe = profile / "local/runtime/Release" / binary.name
        exe.parent.mkdir(parents=True)
        shutil.copy2(binary, exe)
        env = dict(os.environ, QT_QPA_PLATFORM="offscreen", NMSDK_LLM_ENABLE="0")
        for key in ("TEMP", "TMP", "TMPDIR", "HOME", "USERPROFILE", "APPDATA", "LOCALAPPDATA",
                    "XDG_CONFIG_HOME", "XDG_DATA_HOME", "XDG_CACHE_HOME", "XDG_RUNTIME_DIR",
                    "NMSDK_PORTAL_TEST_HOME"):
            env[key] = str(profile)
        env.pop("RDK_LOG_JSON_PATH", None)
        path = "PATH" if os.name == "nt" else "LD_LIBRARY_PATH"
        env[path] = os.pathsep.join(filter(None, (str(binary.parent), env.get(path))))
        result = subprocess.run([exe, *arguments], cwd=exe.parent, env=env, stdin=subprocess.DEVNULL,
                                stdout=subprocess.PIPE, timeout=timeout,
                                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
        return result


def designer_case(binary, case):
    from example_plots import PROJECTS, compare
    if case in PROJECTS:
        os.environ["NMSDK_WATCH_EXAMPLE"] = str(PROJECTS[case])
    result = private_process(binary, [case], timeout=150 if case in PROJECTS else 60)
    lines = result.stdout.splitlines()
    if result.returncode or not lines:
        raise SystemExit(f"DesignerPracticeTest {case} exited {result.returncode}: {result.stdout[-1200:]!r}")
    report = json.loads(lines[-1])
    if case in PROJECTS:
        print(json.dumps(compare(case, report)))
        return
    rows = report["evidence"]
    if (report["test"] != case or not isinstance(rows, list) or len(rows) != int(case == "pass")
            or any(not re.fullmatch("[a-f0-9]{64}", row[k]) for row in rows for k in ("runKey", "proofKey"))):
        raise SystemExit(f"Unexpected Designer practice result for {case}: {report}")
    print(json.dumps(report, separators=(",", ":")))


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
forms.add_argument("--diagram-fit", action="store_true")
forms.add_argument("--tools-help", action="store_true")
forms.add_argument("--other-tools-help", action="store_true")
forms.add_argument("--course-designer", action="store_true")
forms.add_argument("--course-palette", action="store_true")
parser.add_argument("--palette-run", action="store_true", help="Run the previously linked course palette test")
parser.add_argument("--palette-image", type=Path, help="Optional new PNG for --palette-run")
trials = parser.add_mutually_exclusive_group()
trials.add_argument("--pause-resume", action="store_true", help="Pause Fig5, step once and run the remaining ticks")
trials.add_argument("--measure-recorder", action="store_true", help="Measure the Fig5 Watch run with and without Recorder")
parser.add_argument("--fig5-plots", type=Path, nargs=3, metavar=("ZIP", "TRACE", "OUTPUT"),
                    help="Check a downloaded Fig5 project against the corresponding server trace")
parser.add_argument("--designer-case", help="Run one case of an already built --course-designer probe")
parser.add_argument("--watch",action="store_true")
parser.add_argument("--lab",action="store_true")
parser.add_argument("--labbench",action="store_true")
args=parser.parse_args()
if (args.measure_recorder or args.pause_resume) and not args.fig5_plots:
    parser.error("Recorder and pause checks require --fig5-plots")
if args.fig5_plots and (not args.course_designer or args.designer_case is not None):
    parser.error("--fig5-plots requires --course-designer without --designer-case")
if args.designer_case is not None and not args.course_designer:
    parser.error("--designer-case requires --course-designer")
if (args.palette_run and not args.course_palette) or (args.palette_image and not args.palette_run):
    parser.error("--palette-image requires --course-palette --palette-run")
if (args.diagram_fit or args.course_designer or args.course_palette) and any((args.layout, args.watch, args.scenarios, args.lab, args.labbench,
                                 args.historical, args.holdout, args.diagnostic)):
    parser.error("Standalone probes require their own test entry point")
standalone = args.diagram_fit or args.diagram or args.tools_help or args.other_tools_help or args.course_designer or args.course_palette
if args.other_tools_help: args.tools_help=True
if args.lab:args.gui=True
if args.watch: args.layout=True
if args.layout or standalone: args.gui=True
if args.scenarios: args.gui=True
build=args.build.resolve()
exe="NeuroModeler" if args.gui else "NeuroModelerConsole"
target="StructuralGuiProbe" if args.gui else "StructuralSessionProbe"
if args.scenarios: target="ScenarioProbe"
if args.layout: target="GuiLayoutAudit"
if args.diagram: target="ProxyHelpTest"
if args.diagram_fit: target="DiagramFitTest"
if args.course_designer: target="DesignerPracticeTest"
if args.course_palette: target="CoursePulsePalette"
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
if args.course_palette:
    if args.palette_run:
        binary = build / "runtime/Release" / (target + (".exe" if os.name == "nt" else ""))
        image = args.palette_image.resolve() if args.palette_image else None
        if image and (image.exists() or image.suffix.lower() != ".png"):
            parser.error("--palette-image must name a new PNG")
        result = private_process(binary, [str(image)] if image else [], timeout=120)
        if result.returncode or b"Palette: NCoursePulse.Output -> UStatisticDoubleMatrix.InputMatrixData" not in result.stdout:
            raise SystemExit(f"CoursePulsePalette exited {result.returncode}: {result.stdout[-1200:]!r}")
        if image and not image.read_bytes().startswith(b"\x89PNG\r\n\x1a\n"):
            raise SystemExit("Missing palette screenshot")
        sys.stdout.buffer.write(result.stdout)
        raise SystemExit
    entry = root / "Developer/PulseExample/tests/Registry.cpp"
    text = ('#ifndef NMSDK_DEVELOPER_EXAMPLE\n#error Enable NMSDK_DEVELOPER_EXAMPLE in the GUI build\n#endif\n'
            '#define NMSDK_COURSE_PALETTE_TEST\n' + f'#include "{entry.as_posix()}"\n')
elif args.course_designer:
    if args.fig5_plots:
        from fig5_plots import check_download
        binary = build / "runtime/Release" / (target + (".exe" if os.name == "nt" else ""))
        check_download(private_process, binary, *args.fig5_plots, measure=args.measure_recorder,
                       pause=args.pause_resume)
        raise SystemExit
    if args.designer_case is not None:
        designer_case(build / "runtime/Release" / (target + (".exe" if os.name == "nt" else "")),
                      args.designer_case)
        raise SystemExit
    # Keep relative includes in the test anchored to the source directory.
    entry = root / "Tests/Integration/ResearchPortal/DesignerPracticeTest.cpp"
    text = f'#include "{entry.as_posix()}"\n'
elif args.diagram_fit:
    entry = root / "Tests/Integration/ResearchPortal/DiagramFitTest.cpp"
    text = f'#include "{entry.as_posix()}"\n'
elif args.diagram or args.tools_help:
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
if args.gui and not standalone and not args.scenarios and not args.layout and not args.lab:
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
if sys.platform.startswith("linux") and (args.layout or args.lab or args.scenarios or standalone) and (build / "Makefile").is_file():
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
if sys.platform.startswith("linux") and (args.scenarios or args.lab or standalone):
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
if args.diagram_fit or args.course_designer or args.course_palette:
    e=re.sub(r"/subsystem:windows\b", "/subsystem:console", e, flags=re.IGNORECASE)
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
