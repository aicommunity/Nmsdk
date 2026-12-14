"""Exercise multi-source Watch, undo/redo, template and export on copied projects."""
import os
import csv
import sys
from pathlib import Path
from validate import copies, rows, write, execute, sdk

def run(work, exe, fonts, variant, cases):
    assert work.is_relative_to(sdk/'.lab') and __debug__
    runs = rows(work / 'Projects-Validation.csv')
    data = rows(work / 'Signals.csv')
    checks = []
    for project in cases:
        hz, = {int(r['Hz']) for r in runs if Path(r['project']).name == project}
        n, = {int(r['ticks']) for r in data if r['project'] == project}
        src = work / 'samples' / project / '3' / 'project'
        d = copies(src, work/'watch'/variant/project)
        if 'single' in variant:
            ini = d/'project.ini'
            content = ini.read_bytes()
            assert b'<EnginesMode>1</EnginesMode>' in content
            ini.write_bytes(content.replace(b'<EnginesMode>1</EnginesMode>',b'<EnginesMode>0</EnginesMode>'))
        dark = variant.startswith('dark')
        settings = (src/'settings.qt').read_bytes()
        if dark:
            assert b'theme=Modern Light' in settings
            settings = settings.replace(b'theme=Modern Light', b'theme=Modern Dark')
        (d/'settings.qt').write_bytes(settings)
        env = dict(os.environ, NMSDK_TEST_WATCH=str(d), QT_QPA_PLATFORM='offscreen',
                   QT_QPA_FONTDIR=str(fonts), QT_SCALE_FACTOR='1.25' if dark else '1')
        execute(exe,d,['-s','-t',str(n/hz)],d/'watch.log',env)
        for f in ('watch.png','template.xml','panel.png'):
            assert (d/f).stat().st_size>1000
        with (d/'watch.tsv').open(encoding='utf-8',newline='') as f:
            results = list(csv.DictReader(f,delimiter='\t'))
        assert len(results) >= 3
        for r in results:
            print(project, *r.values(),flush=True)
            checks.append([project, variant, *r.values()])
            assert float(r['start']) == 0 and n/hz - 1.1/hz <= float(r['end']) <= n/hz + 1e-8
            assert float(r['min']) < float(r['max'])
            assert float(r['min']) == float(r['min_plot']) and float(r['max']) == float(r['max_plot'])
        write(d.parent/'Display.csv','project variant '+ ' '.join(results[0]),checks)

if __name__ == '__main__':
    run(*(Path(x).resolve(strict=True) for x in sys.argv[1:4]),sys.argv[4],sys.argv[5:])
