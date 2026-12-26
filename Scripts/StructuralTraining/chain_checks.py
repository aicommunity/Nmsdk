"""Exercise Designer -> fresh NeuronLab process on both GUI-created chains."""
from pathlib import Path
import os
import shutil
import subprocess
import sys

root = Path(__file__).resolve().parents[2]
build = Path(sys.argv[1]).resolve()
out = build / sys.argv[2]
out.mkdir(parents=True, exist_ok=False)
runtime = build / 'runtime/Release'
qt = Path(os.environ.get("QT_ROOT", "C:/Qt/5.15.2/msvc2019_64"))
failed = []


def attempt(mode, signal):
    folder = out / mode
    work = folder / 'Bin/Platform/Win'
    configs = folder / 'Bin/Configs'
    work.mkdir(parents=True)
    configs.mkdir()
    for f in runtime.iterdir():
        if f.name == 'GuiLayoutAudit.exe' or f.suffix.lower() in ('.ini', '.conf'):
            shutil.copy2(f, work / f.name)
        elif f.name in ('Styles', 'WatchTemplates', 'WatchPresets'):
            shutil.copytree(f, work / f.name)
    (folder / 'fixture.flag').touch()
    env = dict(os.environ, NMSDK_DESIGN_CHECK=mode, LAYOUT_OUT=folder.as_posix(),
               PATH=os.pathsep.join((str(runtime), str(qt / 'bin'), os.environ['PATH'])),
               LAYOUT_FIXED_SCALE='1', QT_SCALE_FACTOR='1', QT_QPA_PLATFORM='windows',
               QT_PLUGIN_PATH=str(qt / 'plugins'), NMSDK_LAB_HOME=str(folder / 'Lab'),
               NMSDK_TRAINING_USER_DIR=str(folder / 'Training'))
    with (folder / 'designer.log').open('wb') as stream:
        subprocess.run([work / 'GuiLayoutAudit.exe', '--scenario', 'designer'],
                       cwd=work, env=env, stdout=stream, stderr=stream, timeout=100, check=True)
    assert (folder / 'events.txt').read_text(encoding="utf-8").endswith("OK PASS\n")
    project, = list(configs.rglob('project.ini'))
    original = {f: f.read_bytes() for f in project.parent.glob('*.xml')}
    assert original
    lab = folder / 'analysis'
    lab.mkdir()
    del env['NMSDK_DESIGN_CHECK']
    env.update(LAB_MODE='designed', LAB_WIDTH='1366', LAB_HEIGHT='725', LAB_COMPACT='1',
               NMSDK_LAB_HOME=str(lab), NMSDK_LAB_TEST='1', QT_QPA_PLATFORM='offscreen',
               NMSDK_LAB_ASSETS=str(root / 'Bin/Configs/NeuronLab'),
               LAB_CHAIN_CONFIG=project.as_posix(), LAB_CHAIN_OUTPUT=signal)
    with (lab / 'analysis.log').open('wb') as stream:
        subprocess.run([runtime / 'NeuronLabProbe.exe', '--scenario', 'neuron-lab'],
                       cwd=runtime, env=env, stdout=stream, stderr=stream, timeout=180, check=True)
    assert (lab / 'tests.log').read_text(encoding="utf-8").endswith("DONE\n")
    assert all(f.read_bytes() == data for f, data in original.items())
    print(mode, signal, 'PASS', flush=True)


for case, output in [('chain', 'ArticleNeuron2.Output'), ('renamed', 'DendriteB.Output')]:
    try:
        attempt(case, output)
    except (subprocess.SubprocessError, AssertionError, OSError, ValueError) as error:
        print(case, repr(error), flush=True)
        failed.append(case)
sys.exit(bool(failed))
