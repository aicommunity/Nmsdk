"""Plot measured port 3 and the observed front times on the original timeline."""
from multistate_results import rows,out,Path,np

def plot(base):
    events=rows(out/'Events.csv')
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1000" height="670" viewBox="0 0 1000 670">',
         '<rect width="100%" height="100%" fill="white"/><g font-family="Arial, sans-serif" fill="#192d43" font-size="16">']
    def text(x,y,label,size=16):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}">{label}</text>')
    def line(x,y,x1,y1,color,width=1):
        svg.append(f'<path d="M{x:.2f} {y}L{x1:.2f} {y1}" stroke="{color}" stroke-width="{width}"/>')
    def X(t):return 145+1150*t
    text(32,35,'Удержание состояния и повторное возбуждение',25)
    text(32,65,'Потенциал двух участков мембраны, усл. ед.     |     Штрихи внизу каждой панели — разряды клетки',16)
    for i,(mode,label) in enumerate(zip(['hold','once','twice'],['Без торможения','Один тормозный импульс','Два тормозных импульса'])):
        y=207+i*181
        text(32,y-106,label,18)
        for j in range(8):
            line(X(j/10),y-92,X(j/10),y+32,'#e1e9ed')
            if i==2:text(X(j/10)-10,y+54,str(j/10).replace('.',','))
        for tick in (0,.1,.2):
            h=y-round(430*tick)
            line(145,h,950,h,'#b3c4cf')
            text(89,h+5,str(tick).replace('.',','),14)
        key='Reset_'+mode+'_tol'
        for t in [.15,.35]+[.25,.45][:i]:
            color='#008450' if t in [.15,.35] else '#c74918'
            line(X(t),y-92,X(t),y+31,color,1.8)
        t,v=np.loadtxt(base/'ms03reset'/'014'/(key+'_0_1')/'b00001p003.csv',delimiter=',').T
        pts=' '.join(f'{X(ti):.2f},{y-430*vi:.2f}' for ti,vi in zip(t,v))
        svg.append(f'<polyline points="{pts}" stroke="#1757a0" stroke-width="2.5" fill="none"/>')
        for r in events:
            if r['mode']==key and r['implementation']=='Simulink':
                x=X(float(r['time_s']))
                line(x,y+14,x,y+31,'#162a47',1.8)
    text(885,648,'Время, с')
    line(145,635,145,650,'#008450',3)
    text(156,648,'Возбуждение')
    line(344,635,344,650,'#c74918',3)
    text(355,648,'Торможение')
    svg.append('</g></svg>')
    (out/'Switch.svg').write_bytes(('\n'.join(svg)+'\n').encode())

if __name__=='__main__':
    import sys
    plot(Path(sys.argv[1]))
