"""Small OOXML authoring layer for the bounded Russian report."""
from xml.sax.saxutils import escape
from zipfile import ZipFile, ZIP_DEFLATED
import struct
from xml.etree import ElementTree as ET

W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
M='http://schemas.openxmlformats.org/officeDocument/2006/math'
R='http://schemas.openxmlformats.org/officeDocument/2006/relationships'
A='http://schemas.openxmlformats.org/drawingml/2006/main'
WP='http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'
PIC='http://schemas.openxmlformats.org/drawingml/2006/picture'
REL='http://schemas.openxmlformats.org/package/2006/relationships'
CT='http://schemas.openxmlformats.org/package/2006/content-types'


def run(text,size=28,bold=False):
    style='<w:b/>' if bold else ''
    return f'<w:r><w:rPr><w:rFonts w:ascii="Times New Roman" w:hAnsi="Times New Roman"/>{style}<w:sz w:val="{size}"/><w:lang w:val="ru-RU"/></w:rPr><w:t xml:space="preserve">{escape(str(text))}</w:t></w:r>'


def p(text,align='both',size=28,bold=False,before=0,after=80,line=360,indent=709,page=False,keep=False):
    flags=('<w:keepNext/>' if keep else '')+('<w:pageBreakBefore/>' if page else '')
    if align!='both':indent=0
    return f'<w:p><w:pPr>{flags}<w:spacing w:before="{before}" w:after="{after}" w:line="{line}" w:lineRule="auto"/><w:ind w:firstLine="{indent}"/><w:jc w:val="{align}"/></w:pPr>{run(text,size,bold)}</w:p>'


def m(t):return '<m:r><m:t>'+escape(t)+'</m:t></m:r>'
def sub(x,y):return '<m:sSub><m:e>'+m(x)+'</m:e><m:sub>'+m(y)+'</m:sub></m:sSub>'
def frac(x,y):return '<m:f><m:num>'+m(x)+'</m:num><m:den>'+m(y)+'</m:den></m:f>'
def equation(expr,index):
    tab='<w:r><w:tab/></w:r>'
    return '<w:p><w:pPr><w:keepNext/><w:tabs><w:tab w:val="center" w:pos="4677"/><w:tab w:val="right" w:pos="9354"/></w:tabs><w:spacing w:before="180" w:after="180"/></w:pPr>'+tab+'<m:oMath>'+expr+'</m:oMath>'+tab+run('('+str(index)+')')+'</w:p>'


def table(title,widths,rows):
    assert sum(widths)==9354
    borders=''.join(f'<w:{e} w:val="single" w:sz="5" w:color="333333"/>' for e in ('top','bottom','left','right','insideH','insideV'))
    grid=''.join(f'<w:gridCol w:w="{n}"/>' for n in widths)
    xml=p(title,'left',before=140,after=90,line=270,keep=True)
    xml+=f'<w:tbl><w:tblPr><w:tblW w:w="9354" w:type="dxa"/><w:tblBorders>{borders}</w:tblBorders><w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>{grid}</w:tblGrid>'
    for i,row in enumerate(rows):
        xml+='<w:tr><w:trPr><w:cantSplit/>'+('<w:tblHeader/>' if not i else '')+'</w:trPr>'
        for width,cell in zip(widths,row,strict=True):
            xml+=f'<w:tc><w:tcPr><w:tcW w:w="{width}" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>'+p(cell,'center',24,i==0,60,60,250)+'</w:tc>'
        xml+='</w:tr>'
    return xml+'</w:tbl>'


class Book:
    def __init__(self):
        self.body=[];self.images=[]
    def add(self,*blocks):self.body.extend(blocks)
    def section(self,title):
        self.add(p(title,'left',28,True,after=240,page=True,keep=True))
    def fig(self,path,caption):
        data=path.read_bytes()
        assert data[:8]==bytes.fromhex('89504e470d0a1a0a')
        w,h=struct.unpack('>II',data[16:24])
        self.images.append(data);n=len(self.images)
        x=int(min(164,112*w/h)*36000);y=round(x*h/w)
        self.add(f'<w:p><w:pPr><w:keepNext/><w:spacing w:before="100" w:after="50"/><w:jc w:val="center"/></w:pPr><w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{x}" cy="{y}"/><wp:docPr id="{n}" name="Figure {n}" descr="{escape(caption)}"/><a:graphic><a:graphicData uri="{PIC}"><pic:pic><pic:nvPicPr><pic:cNvPr id="{n}" name="image{n}.png"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="im{n}"/><a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{x}" cy="{y}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>',
                 p(f'Рисунок {n} — '+caption,'center',26,after=180,line=260))
    def save(self,path):
        section='<w:sectPr><w:footerReference w:type="default" r:id="footer"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1134" w:bottom="1134" w:left="1701" w:right="850" w:header="708" w:footer="650" w:gutter="0"/><w:titlePg/></w:sectPr>'
        main=f'<w:document xmlns:w="{W}" xmlns:m="{M}" xmlns:r="{R}" xmlns:wp="{WP}" xmlns:a="{A}" xmlns:pic="{PIC}"><w:body>'+''.join(self.body)+section+'</w:body></w:document>'
        footer=f'<w:ftr xmlns:w="{W}"><w:p><w:pPr><w:jc w:val="center"/></w:pPr><w:fldSimple w:instr=" PAGE ">'+run('2',24)+'</w:fldSimple></w:p></w:ftr>'
        rels=f'<Relationships xmlns="{REL}"><Relationship Id="footer" Type="{R}/footer" Target="footer1.xml"/>'
        with ZipFile(path,'x',ZIP_DEFLATED) as z:
            for n,data in enumerate(self.images,1):
                z.writestr(f'word/media/image{n}.png',data)
                rels+=f'<Relationship Id="im{n}" Type="{R}/image" Target="media/image{n}.png"/>'
            z.writestr('word/document.xml',main)
            z.writestr('word/footer1.xml',footer)
            z.writestr('word/_rels/document.xml.rels',rels+'</Relationships>')
            z.writestr('_rels/.rels',f'<Relationships xmlns="{REL}"><Relationship Id="doc" Type="{R}/officeDocument" Target="word/document.xml"/></Relationships>')
            z.writestr('[Content_Types].xml',f'<Types xmlns="{CT}"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="png" ContentType="image/png"/><Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/><Override PartName="/word/footer1.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.footer+xml"/></Types>')
        with ZipFile(path) as z:
            assert z.testzip() is None
            for name in z.namelist():
                if not name.endswith('.png'):ET.fromstring(z.read(name))
            root=ET.fromstring(z.read('word/document.xml'))
            return {k:len(root.findall('.//{*}'+k)) for k in ('oMath','tbl','drawing','pageBreakBefore')}

