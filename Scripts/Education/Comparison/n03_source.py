"""Read the 2012 manuscript in place. Only original coordinates and hashes are published."""
from pathlib import Path
import numpy as np
from PIL import Image
import olefile,hashlib,sys,csv

def spans(cols):
    groups=np.split(cols,np.where(np.diff(cols)>1)[0]+1)
    return [(v[0],v[-1]) for v in groups]

def measure(folder):
    raster=folder/'Pic3.png'
    manuscript=folder/'2012-Bakhshiev_CRDI_RTC_Spb.doc'
    with olefile.OleFileIO(str(manuscript)) as f:
        offset=f.openstream('Data').read().find(raster.read_bytes())
        assert offset>=0
        text=f.openstream('WordDocument').read().decode('utf-16le',errors='ignore')
        assert 'увеличенной в 10 раз постоянной времени мембраны' in text
        assert 'Рис. 4. Реакции модели нейрона при различных постоянных времени мембраны' in text
    data=np.asarray(Image.open(raster).convert('L'))
    assert data.shape==(553,1196)
    events=[];curves=[];bands=[]
    for threshold in (48,96,144):
        black=data<threshold
        ticks=np.flatnonzero(black[448:459,40:1100].all(axis=0))+40
        assert ticks.tolist()==[69,259,449,638,828,1018]
        slope,x0=np.polyfit(np.arange(6),ticks,1)
        assert np.max(abs(ticks-x0-np.arange(6)*slope))<.5
        def seconds(x):return 5+(x-x0)/slope
        series=[]
        for name,y in [('input',22),('Mixed',130),('Slow',346)]:
            # Exclude axes, dots and labels. Two adjacent dark columns can
            # belong to the same short pulse. Preserve both limits.
            cols=np.flatnonzero(black[y+3:y+57,31:1050].sum(axis=0)>47)+31
            for i,(l,r) in enumerate(spans(cols)):
                assert r-l<=1
                series.append([name,i+1,l,r,(l+r)/2,seconds((l+r)/2)])
        if events:assert events==series
        events=series
    for name,y0,scale in [('Mixed',308,.01/31),('Slow',524,.001/31)]:
        # Keep only observed single-row positions, excluding dashed grid
        # lines, axes and steep edges with more than one candidate row.
        for x in range(ticks[0]+1,ticks[-1]):
            if x in ticks:continue
            y=np.flatnonzero(data[y0-76:y0,x]<96)+y0-76
            y=y[(y!=y0-31)&(y!=y0-62)]
            for row in y:bands.append([name,x,row,seconds(x),(y0-row)*scale,scale])
            if len(y)!=1:continue
            row=int(y[0])
            curves.append([name,x,row,seconds(x),(y0-row)*scale,scale])
    root=Path('Docs/Audit/Neuron-Models-Comparison/Results/N03-Source')
    root.mkdir(exist_ok=True,parents=True)
    def write(name,columns,rows):
        with (root/(name+'.csv')).open('w',encoding='utf-8-sig',newline='') as f:
            csv.writer(f).writerows([columns.split(),*rows])
    sha=lambda path:hashlib.sha256(path.read_bytes()).hexdigest()
    write('Origin','doc_sha256 png_sha256 embedded_offset x_at_5 px_per_s ticks_x horizontal_1px_ms',[
        [sha(manuscript),sha(raster),offset,x0,slope,' '.join(map(str,ticks)),1000/slope]])
    write('Events','signal event first_px last_px center_px time_s',events)
    write('Potentials','signal x_px y_px time_s potential_au pixel_au',curves)
    write('Pixels','signal x_px y_px time_s potential_au pixel_au',bands)
    print(x0,slope,len(events),len(curves))

if __name__=='__main__':measure(Path(sys.argv[1]))
