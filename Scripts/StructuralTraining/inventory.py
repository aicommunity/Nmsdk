"""Find layout constraints for visual review. Counts are hints, not failures."""
from pathlib import Path
import csv,re,sys
from xml.etree import ElementTree as ET
root=Path(__file__).resolve().parents[2]
scope=['Rdk/GUI/Qt','App/NeuroModeler','Libraries/Nmsdk-PulseLib/GUI/Qt']
out=Path(sys.argv[1])
out.mkdir(parents=True,exist_ok=True)
with (out/'Inventory.csv').open('w',encoding='utf-8-sig',newline='') as stream:
    writer=csv.writer(stream)
    writer.writerow(['path','class','controls','minimum','maximum','fixed','scroll','settings'])
    for folder in scope:
        for path in sorted((root/folder).rglob('*')):
            if path.suffix not in ('.ui','.cpp'):continue
            if 'build' in path.parts or path.name.startswith(('moc_','qrc_')):continue
            src=path.read_text(encoding='utf-8-sig',errors='replace')
            if path.suffix=='.ui':
                form=ET.fromstring(src)
                cls=form.findtext('class')
                count=len(form.findall('.//widget'))
            else:
                if not re.search(r'QWidget|QDialog|QMainWindow|QLayout|QToolBar|QSplitter|QFormLayout|QVBoxLayout|QHBoxLayout',src):continue
                cls=path.stem
                count=len(re.findall(r'\bnew Q[A-Z]',src))
            row=[len(re.findall(pattern,src)) for pattern in (
                r'setMinimum(Width|Height|Size)|name="minimumSize"',
                r'setMaximum(Width|Height|Size)|name="maximumSize"',
                r'setFixed(Size|Width|Height)',r'QScrollArea|QAbstractScrollArea',r'QSettings|preferences\(|saveGeometry\(')]
            writer.writerow([path.relative_to(root).as_posix(),cls,count,*row])
