"""Capture the ten missing project views from isolated saved Qt copies."""
from check_descriptions import projects, samples, execute, verify, check_offscreen
from description_cycles import signature
from campaign import Path, root, table, sys
import hashlib, os, shutil
from PIL import Image


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def capture(gui, base):
    check_offscreen(gui)
    out=root/'Screenshots/Reopened'
    rows=[]
    for src in projects():
        if src.parent.name!='Article2022' and src.name!='IaFMidpoint':
            continue
        d=base/src.name
        d.mkdir(parents=True)
        for f in ('project.ini','README.md','Interface.xml','Model_00.xml','Parameters_00.xml'):
            shutil.copyfile(src/f,d/f)
        env=dict(os.environ,QT_QPA_PLATFORM='offscreen',QT_QPA_FONTDIR=str(gui.parent/'lib/fonts'),
                 NMSDK_EDUCATION_CAPTURE=str(d))
        execute(gui,d,[],d/'save.log',dict(env,NMSDK_EDUCATION_SAVE_COPY='1',NMSDK_EDUCATION_DESCRIPTION='1'))
        verify(src,d)
        assert signature(src)==signature(d)
        args=['-s'] if src.name=='IaFMidpoint' else ['-s','-t','0.4']
        execute(gui,d,args,d/'open.log',env)
        verify(src,d)
        assert signature(src)==signature(d)
        out.mkdir(exist_ok=True)
        for view in ('scheme1','watch','description'):
            image=d/(view+'.png')
            with Image.open(image) as im:
                im.load()
                assert min(im.size)>100 and im.convert('L').getextrema()[1]-im.convert('L').getextrema()[0]>100
                size=im.size
            target=out/(src.name+'-'+view+'.png')
            shutil.copyfile(image,target)
            assert sha(image)==sha(target)
            rows.append([src.relative_to(samples).as_posix(),view,*size,sha(target),sha(gui),
                         sha(d/'Model_00.xml'),sha(d/'Parameters_00.xml'),sha(d/'Interface.xml')])
        print(src.name,flush=True)
    assert len(rows)==30
    table('Screenshots/Reopened/Views','project view width height png_sha256 gui_sha256 model_sha256 parameters_sha256 interface_sha256',rows)


def gallery():
    from verified_map import rows
    folder=root/'Screenshots'
    saved=rows('Screenshots/Reopened/Views.csv')
    detail={(r['project'],r['view']):r for r in saved}
    assert len(detail)==len(saved)==30
    descriptions=rows('Project-Descriptions.csv')
    assert len({r['project'] for r in descriptions})==29
    lines=['# Проекты NeuroModeler. Схемы и графики','',
           'Откройте описание опыта по названию проекта. Та же инструкция доступна в NeuroModeler. '
           'В ней приведены источник, условия и порядок повторения. Снимки показывают расположение компонентов и '
           'вид вкладки наблюдения. Численные оценки и ограничения приведены в [карте соответствий](../Verified-Map-RU.md).','',
           'Для девяти проектов Article2022 и IaFMidpoint приведены новые снимки после сохранения и повторного открытия '
           'в Qt. В столбце «Описание в Qt» показано начало текста при сохранении. '
           'В [протоколе](Reopened/Views.csv) указаны размеры и контрольные суммы. '
           'Для остальных 19 проектов использованы снимки ранее выполненных проверок.','',
           '| Проект | Опыт | Схема | Графики | Описание в Qt |',
           '|---|---|---|---|---|']
    for row in sorted(descriptions,key=lambda r:r['project']):
        project=row['project']
        name=project.split('/')[-1]
        source=samples/project/'README.md'
        assert hashlib.sha256(source.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==row['sha256_lf']
        ref='../../../../'+source.resolve().relative_to(Path.cwd()).as_posix()
        fields=[f'[{name}]({ref})',row['title'].replace('|','&#124;')]
        for v,label in [('scheme1','Схема'),('watch','Графики'),('description','Текст')]:
            info=detail.pop((project,v),None)
            if info is None and v=='description':
                fields.append('—')
                continue
            path=('Reopened/' if info else '')+name+'-'+v+'.png'
            with Image.open(folder/path) as im:
                im.verify()
                if info:
                    assert im.size==(int(info['width']),int(info['height']))
                    assert sha(folder/path)==info['png_sha256']
            fields.append(f'[{label}]({path})')
        lines.append('| '+' | '.join(fields)+' |')
    assert not detail
    (folder/'README-RU.md').write_bytes(('\n'.join(lines)+'\n').encode())


if __name__=='__main__':
    capture(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).resolve())
    gallery()
