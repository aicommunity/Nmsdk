"""Build the QtTest driver in a Linux Release Ninja tree (Qt 5 or 6). No product file is patched."""
import os,sys,subprocess,re
from pathlib import Path
root=Path(__file__).resolve().parents[2]
build=Path(sys.argv[1]).resolve()
backend=sys.argv[2]
assert backend in ('xcb','wayland','offscreen')
source=root/'App/NeuroModeler/main.cpp'
header=root/'Tests/Integration/GUI/NeuronLabProbe.h'
test=(source.read_text(encoding="utf-8-sig")
      .replace("QProgressDialog* d(NULL);",f'#include "{header.as_posix()}"\nQProgressDialog* d(NULL);')
      .replace("    const int result=a.exec();","    lab_test::after(controller);\n    const int result=a.exec();")
      .replace("QApplication a(argc, argv);",'QApplication a(argc, argv); a.setApplicationName("NeuronLabProbe");'))
assert "lab_test::after" in test
(build/'NeuronLabProbe.cpp').write_text(test,encoding='utf8')
blocks=(build/'build.ninja').read_text(encoding='utf8').split('\n\n')
edges=[block[block.rindex('\nbuild ')+1:] if '\nbuild ' in block else block for block in blocks if re.search(r'^build (?:\S*/NeuroModeler\.dir/main\.cpp\.o: CXX_COMPILER|\S*/NeuroModeler: CXX_EXECUTABLE_LINKER)',block,re.M)]
assert len(edges)==2,'Build NeuroModeler and NeuroModelerConsole first in a single-configuration Ninja tree'
link=next(block for block in edges if 'CXX_EXECUTABLE_LINKER' in block)
binary=link.split()[1].rstrip(':')
binary_dir=(build/binary).parent
ninja='\n\n'.join(edges)
ninja=re.sub(r' \|\| [^\n]+','',ninja)
ninja=re.sub(r'  POST_BUILD = .*','  POST_BUILD = :',ninja)
ninja=ninja.replace('  INCLUDES = ',f'  INCLUDES = -I"{source.parent}" -I"{root}/Libraries/Nmsdk-PulseLib" ')
ninja=ninja.replace(binary+': ','NeuronLabProbe: ').replace(str(source),'NeuronLabProbe.cpp').replace('main.cpp.o','NeuronLabProbe.cpp.o')
assert 'build NeuronLabProbe:' in ninja and ' NeuronLabProbe.cpp' in ninja
(build/'NeuronLabProbe.ninja').write_text('builddir = lab-cache\ninclude CMakeFiles/rules.ninja\n'+ninja+'\n')
subprocess.run(['ninja','-f','NeuronLabProbe.ninja'],cwd=build,check=True)
out=build/'LabChecks'/backend
for mode,factor in [('inventory',1),('smoke',1),('visual',1.5),('handoff',1.25)]:
    folder=out/mode;folder.mkdir(parents=True,exist_ok=True)
    env=dict(os.environ,PATH=str(binary_dir)+':'+os.environ['PATH'],QT_QPA_PLATFORM=backend,QT_SCALE_FACTOR=str(factor),
             LAB_WIDTH='1280',LAB_HEIGHT='680',LAB_MODE=mode,NMSDK_TRAINING_LANGUAGE='ru',
             NMSDK_LAB_HOME=str(folder),NMSDK_LAB_TEST='1',NMSDK_LAB_ASSETS=str(root/'Bin/Configs/NeuronLab'))
    log=folder/'tests.log';log.write_text('')
    subprocess.run([build/'NeuronLabProbe','--scenario','neuron-lab'],env=env,cwd=binary_dir,timeout=300,check=True)
    assert not any(x.startswith(('FAIL ','CLIP ','ERROR ')) for x in log.read_text().splitlines())
