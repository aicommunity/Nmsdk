"""Small SVG primitives shared by the numerical comparison plots."""
from xml.sax.saxutils import escape
from xml.etree import ElementTree as ET
from campaign import root

ink='#15374b';muted='#465f70';grid='#d5e0e6';green='#007567';rust='#b84d18';blue='#234fa6'
def number(v):return ('%g'%v).replace('.',',')
class Chart:
    def __init__(self,width,height):
        self.items=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}" font-family="Arial,sans-serif" fill="{ink}">',
                    f'<rect width="{width}" height="{height}" fill="white"/>']
    def label(self,x,y,t,k=18,c=ink,anchor='start',weight=400):
        self.items.append(f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{k}" font-weight="{weight}" fill="{c}">{escape(str(t))}</text>')
    def line(self,x,y,r,b,c=grid,w=1):
        self.items.append(f'<path d="M{x} {y}L{r} {b}" stroke="{c}" stroke-width="{w}"/>')
    def rect(self,x,y,w,h,c):
        self.items.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{c}"/>')
    def point(self,x,y,c,r=4):
        self.items.append(f'<circle cx="{x}" cy="{y}" r="{r}" fill="{c}"/>')
    def draw(self,points,c,w=2,dots=False):
        a=' '.join(f'{x:.2f},{y:.2f}' for x,y in points)
        self.items.append(f'<polyline points="{a}" stroke="{c}" stroke-width="{w}" fill="none" stroke-linejoin="round"/>')
        if dots:
            for x,y in points:self.point(x,y,c,4)
    def legend(self,x,y,c,name):
        self.line(x,y-6,x+27,y-6,c,4)
        self.label(x+36,y,name,17,c)
    def save(self,name):
        svg='\n'.join(self.items+['</svg>'])+'\n'
        ET.fromstring(svg)
        (root/'Figures'/name).write_bytes(svg.encode())
