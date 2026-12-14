"""Original SVG based on the processed N02 size and convergence tables."""
from campaign import root

def plot(points,spec):
    sizes=[1,2,3,4,6]
    rates=[2000,4000,8000,16000,32000]
    svg=['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="555" viewBox="0 0 1120 555">',
         '<rect width="100%" height="100%" fill="white"/>',
         '<g font-family="Segoe UI, sans-serif" fill="#192b3a">']
    def text(x,y,s,size=16,align='start',bold=False):
        svg.append(f'<text x="{x}" y="{y}" text-anchor="{align}" font-size="{size}" font-weight="{600 if bold else 400}">{s}</text>')
    def line(x,y,a,b,color='#dbe3eb',w=1):
        svg.append(f'<path d="M{x},{y} L{a},{b}" stroke="{color}" stroke-width="{w}"/>')
    text(55,43,'Отклик на одиночный импульс длиной 1 мс',26,bold=True)
    text(55,74,'Три участка дендрита. Измерение от переднего фронта до конца записи.',17)
    labels=['Рис. 7б','NArticleNeuron','PulseLib','PulseLib с отсечением']
    colors=['#343d4a','#007883','#b64b1c','#6a4fa2']
    text(58,126,'Число импульсов при шаге 0,03125 мс',19,bold=True)
    text(601,126,'Один сегмент тела при уменьшении шага',19,bold=True)
    for i,origin in enumerate([77,622]):
        def y(v):return 401-30*v
        for v in range(0,9):
            text(origin-17,y(v)+5,str(v),14,'end')
            line(origin,y(v),origin+420,y(v))
        for j,label in enumerate(sizes if i==0 else ['0,5','0,25','0,125','0,0625','0,03125']):
            x=origin+40+85*j
            text(x,426,str(label),15,'middle')
            for k,(g,impl) in enumerate([(None,None),('SizeD3','NArticleNeuron'),('SizeD3','PulseLib'),('SizeD3Clip','PulseLib')]):
                if not k:
                    if i:continue
                    value=spec['figure7b_counts'][j]
                else:value=points[g,rates[j] if i else rates[-1],impl,1 if i else sizes[j]]
                left=x+15*(k-1.5)-6
                svg.append(f'<rect x="{left}" y="{y(value)}" height="{30*value}" width="12" rx="1.5" fill="{colors[k]}"/>')
                text(left+6,y(value)-6,str(value),12,'middle')
        text(origin+210,456,'Сегменты тела' if not i else 'Шаг интегрирования, мс',16,'middle')
    for j,left in enumerate([107,314,572,778]):
        line(left,508,left+19,508,colors[j],8)
        text(left+30,513,labels[j],16)
    svg.append('</g></svg>')
    (root/'Figures/Size-2015.svg').write_text('\n'.join(svg)+'\n',encoding='utf8')
