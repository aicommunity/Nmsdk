"""Check the project descriptions with the Qt Widgets test build on private copies.

Run from the Nmsdk root. Pass an isolated NeuroModeler.exe and a new output
directory. Build with NMSDK_EDUCATION_TEST=ON and NMSDK_USE_WEBENGINE=OFF.
"""
import argparse
import csv
import hashlib
import os
from pathlib import Path
import re
import shutil
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from projects import samples
from run import execute


def projects():
    for group in ('Article2022', 'ModelComparison'):
        for p in sorted((samples / group).glob('*/project.ini')):
            yield p.parent


def verify(project, folder):
    if project.name == 'IaFMidpoint':
        import xml.etree.ElementTree as ET
        for file in ('Model_00.xml', 'Parameters_00.xml'):
            node = ET.fromstring((folder/file).read_bytes().decode('cp1251'))
            key = 'Model/Components/NIaF/Components/Soma1/Components/ExcChannel/Parameters/UseMidpointCurrent'
            assert node.findtext(key) == '1', (folder, file, key)
    data = (project / 'README.md').read_bytes()
    source = data.decode('utf-8')
    title = source.splitlines()[0].removeprefix('# ')
    links = re.findall(r'\]\((https://[^)]+)\)', source)
    assert links and '## Как повторить опыт' in source and 'Объём воспроизведения' in source, project
    assert (folder / 'README.md').read_bytes() == data, project
    for p in (project, folder):
        ini = (p / 'project.ini').read_bytes()
        assert b'<ProjectDescriptionFileName>README.md</ProjectDescriptionFileName>' in ini, p
    text = (folder / 'description.txt').read_text(encoding='utf-8')
    assert text.startswith(title) and 'Как прочитать результат' in text, project
    assert text.splitlines()[-len(links):] == links, (project, text.splitlines()[-len(links):])
    assert (folder / 'description.png').read_bytes().startswith(b'\x89PNG'), project
    return [project.relative_to(samples).as_posix(), title, links[0], len(links),
            hashlib.sha256(data.replace(b'\r\n', b'\n')).hexdigest()]


def report(path, rows):
    with path.open('w', encoding='utf-8-sig', newline='') as f:
        csv.writer(f, lineterminator='\n').writerows([
            ['project', 'title', 'source', 'visible_links', 'sha256_lf', 'gui_saves'], *rows])


def check_offscreen(gui):
    # The isolated Windows test deployment ships its own Qt plugins.
    plugin = gui.parent / 'platforms' / 'qoffscreen.dll'
    if os.name == 'nt' and not plugin.is_file():
        raise SystemExit(f'Offscreen test GUI requires {plugin}. Application was not started.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('gui', type=Path)
    parser.add_argument('output', type=Path)
    parser.add_argument('--cycles', type=int, default=3)
    parser.add_argument('--project', choices=[p.name for p in projects()])
    args = parser.parse_args()
    gui = args.gui.resolve(strict=True)
    check_offscreen(gui)
    root = args.output.resolve()
    assert args.cycles > 0 and not root.is_relative_to(samples.resolve())
    root.mkdir(parents=True)
    rows = []
    for project in projects():
        if args.project and project.name != args.project:
            continue
        previous = project
        for i in range(args.cycles):
            folder = root / str(i + 1) / project.name
            folder.mkdir(parents=True)
            for name in ('project.ini', 'README.md', 'Interface.xml', 'Model_00.xml', 'Parameters_00.xml'):
                shutil.copyfile(previous / name, folder / name)
            env = dict(os.environ, QT_QPA_PLATFORM='offscreen',
                       QT_QPA_FONTDIR=str(gui.parent / 'lib/fonts'),
                       NMSDK_EDUCATION_CAPTURE=str(folder), NMSDK_EDUCATION_SAVE_COPY='1',
                       NMSDK_EDUCATION_DESCRIPTION='1')
            execute(gui, folder, [], folder / 'save.log', env)
            row = verify(project, folder)
            previous = folder
        rows.append(row + [args.cycles])
    report(root / 'Project-Descriptions.csv', rows)


if __name__ == '__main__':
    main()
