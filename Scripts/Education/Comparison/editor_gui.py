"""Verify the Qt property inspector on test-only Fig5 copies. Use the offscreen test build."""
from collections import defaultdict
from pathlib import Path
import hashlib
import os
import shutil
import sys
import xml.etree.ElementTree as ET

from check_descriptions import check_offscreen, execute, samples
from parallel_parents import write
from reference_hints import RU


def check(folder, variant):
    doc = ET.parse(RU/(variant+'.xml'))
    expected = {e.tag: e.tag+' — '+e.findtext('Header')+' '+e.findtext('Description')
                for e in doc.find('Properties')}
    lines = (folder/'editor.txt').read_text(encoding="utf-8").splitlines()
    assert [x for x in lines if x.startswith('class ')] == ['class '+variant]*2, (variant,lines[:2])
    assert lines.count('accepted 0.125') == 2
    assert lines.count('rejected 0.29999999999999999') == 2
    assert lines.count('coord 18 10 1') == 2
    assert sum(x.startswith('message ') and 'Gain' in x for x in lines) == 2
    for mode in ('tabbed','unified'):
        found = defaultdict(set)
        for line in lines:
            if line.startswith("hint\t"+mode+"\t"):
                _,_,name,text = line.split('\t',3)
                found[name].add(text)
        assert len(expected) == 64
        for key, text in expected.items():
            assert found[key] == {text}, (variant,mode,key,found[key])
        for page in ('','-error','-Mode','-SynapseSites','-Nd'):
            assert (folder/(mode+page+'.png')).read_bytes().startswith(b'\x89PNG')
        digest = hashlib.sha256('\n'.join(sorted(expected.values())).encode()).hexdigest()
        yield [variant, mode, len(expected), digest, '0.125x', '0.29999999999999999',
               '0,125', '0.125', '7 8 error', '18 10 1']


def main(gui, base):
    assert not base.exists() and not base.is_relative_to(samples.resolve())
    check_offscreen(gui)
    runtime = gui.parent
    env = dict(os.environ, QT_QPA_PLATFORM='offscreen', QT_QPA_FONTDIR=str(runtime/'lib/fonts'),
               QT_QPA_PLATFORM_PLUGIN_PATH=str(runtime/'platforms'), NMSDK_EDUCATION_SAVE_COPY='1',
               NMSDK_EDUCATION_EDITOR='1')
    results = []
    for variant in ('NArticleNeuron','NArticleNeuron2015','NArticleNeuron2022Table','NArticleNeuronN01'):
        desc = runtime.parents[1]/'ClDesc/PulseLibrary/ru-RU'/(variant+'.xml')
        assert desc.read_bytes() == (RU/desc.name).read_bytes()
        folder = base/variant
        shutil.copytree(samples/'Article2022/Fig5',folder)
        for file in ('Model_00.xml','Parameters_00.xml'):
            p = folder/file
            data = p.read_bytes()
            tag = b'<CSNM Class="NArticleNeuron">'
            assert data.count(tag) == 1
            start = data.index(tag)
            end = data.index(b'</CSNM>',start)
            cell = data[start:end].replace(tag,b'<CSNM Class="'+variant.encode()+b'">')
            if variant == 'NArticleNeuronN01':
                for key,old,new in [('Mode',3,1),('Nd',0,4)]:
                    a = f'>{old}</{key}>'.encode()
                    assert cell.count(a)==1
                    cell = cell.replace(a,f'>{new}</{key}>'.encode())
            p.write_bytes(data[:start]+cell+data[end:])
        execute(gui,folder,[],folder/'run.log',dict(env,NMSDK_EDUCATION_CAPTURE=str(folder)))
        results.extend(check(folder,variant))
        print(variant, 'ok', flush=True)
    write('Editor-GUI','class mode descriptions sha256 invalid_gain preserved_gain valid_gain '
          'accepted_gain invalid_coord preserved_coord',results)


if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).resolve())
