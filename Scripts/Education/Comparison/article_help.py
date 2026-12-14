"""Refresh only the nine Qt description records after check_descriptions.py."""
from check_descriptions import samples,verify,execute,check_offscreen
from description_cycles import audit
from saved_views import sha,gallery
from campaign import root,sys,Path,table
from table2022_results import rows
from PIL import Image
import os,shutil

def capture(gui,base):
    check_offscreen(gui)
    assert b'NMSDK_EDUCATION_DESCRIPTION' in gui.read_bytes()
    for src in sorted((samples/'Article2022').glob('Fig*')):
        previous=src
        for cycle in range(1,4):
            dst=base/src.name/str(cycle)/src.name
            dst.mkdir(parents=True,exist_ok=False)
            for name in ['project.ini','README.md','Model_00.xml','Parameters_00.xml','Interface.xml']:
                shutil.copyfile(previous/name,dst/name)
            env=dict(os.environ,QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR=str(gui.parent/'lib/fonts'),
                     NMSDK_EDUCATION_CAPTURE=str(dst.resolve()),NMSDK_EDUCATION_SAVE_COPY='1',
                     NMSDK_EDUCATION_DESCRIPTION='1')
            execute(gui,dst.resolve(),[],dst/'save.log',env)
            verify(src,dst)
            previous=dst

def refresh(gui,base):
    names=['Project-Descriptions','Description-Cycles','Screenshots/Reopened/Views']
    docs,cycles,views=[rows(root/(name+'.csv')) for name in names]
    assert [len(x) for x in (docs,cycles,views)]==[29,87,30]
    changes=[]
    for src in sorted((samples/'Article2022').glob('Fig*')):
        key=src.relative_to(samples).as_posix()
        updated,info=audit(src,base/src.name)
        doc,=[x for x in docs if x['project']==key]
        assert list(doc.values())[:3]==info[:3]
        doc.update(zip(doc,info,strict=True))
        for r in updated:
            item,=[x for x in cycles if x['project']==key and int(x['cycle'])==r[1]]
            assert list(item.values())[:7]==list(map(str,r[:7]))
            item.update(zip(item,r,strict=True))
        view,=[x for x in views if x['project']==key and x['view']=='description']
        d=base/src.name/'3'/src.name
        text=(d/'description.txt').read_text(encoding='utf-8')
        assert all(w in text for w in ['C2','C3','UsePresynapticInhibition','ZeroInitialChannels','InhibitionCoeff'])
        png=d/'description.png'
        with Image.open(png) as im:
            assert im.size==(int(view['width']),int(view['height']))
            im.verify()
        view.update(png_sha256=sha(png),gui_sha256=sha(gui),model_sha256=sha(d/'Model_00.xml'),
                    parameters_sha256=sha(d/'Parameters_00.xml'),interface_sha256=sha(d/'Interface.xml'))
        changes.append((png,root/'Screenshots/Reopened'/(src.name+'-description.png')))
    assert len(changes)==9
    for source,dest in changes:shutil.copyfile(source,dest)
    for name,data in zip(names,[docs,cycles,views],strict=True):
        table(name,' '.join(data[0]),[list(x.values()) for x in data])
    gallery()

if __name__=='__main__':
    gui=Path(sys.argv[1]).resolve(strict=True)
    base=Path(sys.argv[2]).resolve()
    if sys.argv[3:]==['--capture']:capture(gui,base)
    refresh(gui,base)
