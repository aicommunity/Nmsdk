"""Replay modal matrix edits with the isolated offscreen NeuroModeler test build."""
from pathlib import Path
import math
import os
import shutil
import sys

from check_descriptions import check_offscreen, execute, samples
from native import xml, read, save
from parallel_parents import write

files = ('project.ini','Model_00.xml','Parameters_00.xml','Interface.xml','README.md')
start = (1.e-9, math.nextafter(.01, 1.), -.07, 1.234567890123456e14)
cases = ('cancel','bad_token','missing_element','overflow','valid')


def prepare(folder):
    for name in files[1:3]:
        path = folder/name
        doc = read(path)
        components = doc.find('Model/Components')
        assert components.find('MatrixSource') is None
        cell = xml.SubElement(components,'MatrixSource',Class='UMatrixSource')
        components.set('Size',str(len(components)))
        params = xml.SubElement(cell,'Parameters')
        xml.SubElement(params,'Coord',Type='MVector<d>',Size='3',PType='257',IoType='17').text='40 26 1'
        matrix = xml.SubElement(params,'DoubleMatrix',Type='MDMatrix<d>',Rows='2',Cols='2',PType='273',IoType='17')
        matrix.text = '{} {}\n{} {}'.format(*start)
        save(path,doc)


def values(text):
    return tuple(map(float,text.split()))


def check_xml(folder, expected):
    for name in files[1:3]:
        matrix = read(folder/name).find('Model/Components/MatrixSource/Parameters/DoubleMatrix')
        assert matrix is not None, (folder,name)
        assert (matrix.get('Rows'),matrix.get('Cols')) == ('2','2')
        assert values(matrix.text)==expected, (folder,name,matrix.text,expected)


def main(gui, base):
    assert not base.exists() and not base.is_relative_to(samples.resolve())
    check_offscreen(gui)
    runtime=gui.parent
    env=dict(os.environ,QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR=str(runtime/'lib/fonts'),
             QT_QPA_PLATFORM_PLUGIN_PATH=str(runtime/'platforms'),NMSDK_EDUCATION_SAVE_COPY='1',
             NMSDK_EDUCATION_EDITOR='1')
    env.pop('NMSDK_EDUCATION_UNIFIED',None)
    results=[]
    for mode in ('tabbed','unified'):
        previous=samples/'Article2022/Fig5'
        before=start
        if mode=='unified':
            env['NMSDK_EDUCATION_UNIFIED']='1'
        for cycle in range(1,5):
            folder=base/mode/str(cycle)
            folder.mkdir(parents=True)
            for name in files:
                shutil.copyfile(previous/name,folder/name)
            if cycle==1:
                prepare(folder)
            check_xml(folder,before)
            # Cycle four verifies the final reload, then confirms without changing the values.
            value=min(cycle,3)
            good=f'{value},125 1e-9\n-0,07 0.010000000000000002'
            after=values(good.replace(',','.'))
            execute(gui,folder,[],folder/'run.log',dict(env,NMSDK_EDUCATION_CAPTURE=str(folder),
                                                        NMSDK_EDUCATION_MATRIX_VALUE=good))
            lines=(folder/'editor.txt').read_text(encoding='utf-8').splitlines()
            assert len(lines)==len(cases)
            for i,line in enumerate(lines):
                index,old,new=line.split('\t')
                assert int(index)==i and values(old)==before and values(new)==(after if i==4 else before), line
                assert (folder/f'matrix-{i}.png').read_bytes().startswith(b'\x89PNG')
                if 0<i<4:
                    assert (folder/f'rejected-{i}.png').read_bytes().startswith(b'\x89PNG')
                results.append([mode,cycle,cases[i],old,new])
            check_xml(folder,after)
            previous,before=folder,after
            print(mode,cycle,'ok',flush=True)
    write('Editor-Matrix-GUI','mode cycle operation before after',results)


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).resolve())
