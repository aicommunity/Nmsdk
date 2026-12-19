"""Preserve sparse native chart caches for readers that do not recalculate formulas.

The exporter coerces null to 0 in a dense series. For sparse series book.mjs
keeps only the range formula. Fill empty caches from that formula's saved cells,
omitting missing points. This changes neither the cell values nor chart bindings.
"""
import re,zipfile
from xml.etree import ElementTree as ET
from collect import out

file=out/'Результаты.xlsx'
tmp=file.with_suffix('.tmp')
with zipfile.ZipFile(file) as src,zipfile.ZipFile(tmp,'w') as dst:
    sheet=ET.fromstring(src.read('xl/worksheets/sheet1.xml'))
    values={c.attrib['r']:c.findtext('{*}v') for c in sheet.findall('.//{*}c')}
    def cache(m):
        col,first,end=m.group(2,3,4)
        count=int(end)-int(first)+1
        data=[values.get(col+str(i)) for i in range(int(first),int(end)+1)]
        assert count==13 and any(v is not None for v in data)
        points=''.join(f'<c:pt idx="{i}"><c:v>{float(v):.17g}</c:v></c:pt>'
                       for i,v in enumerate(data) if v is not None)
        return m[1]+f'<c:ptCount val="{count}"/>'+points
    for entry in src.infolist():
        data=src.read(entry)
        if '/charts/chart' in entry.filename:
            text=re.sub(r"(<c:f>'Сравнение'!\$([A-Z]+)\$(\d+):\$\2\$(\d+)</c:f><c:numCache><c:formatCode>General</c:formatCode>)<c:ptCount val=\"0\"\s*/>",
                        cache,data.decode('utf8'))
            data=text.encode('utf8')
            for val in ET.fromstring(data).findall('.//{*}val'):
                assert val.findall('.//{*}pt')
        dst.writestr(entry,data)
tmp.replace(file)
