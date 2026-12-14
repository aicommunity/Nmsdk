"""Independent calibration of the author-supplied raster. No image is copied to the report."""
from PIL import Image
from pathlib import Path
from zipfile import ZipFile
from io import BytesIO
import numpy as np
import csv,hashlib,sys

def evaluate(folder):
    raster=folder/'Eng/pic/renshaw pulses 2.png'
    x=np.asarray(Image.open(raster).convert('L'))
    assert x.shape==(194,950)
    doc,=[p for p in (folder/'Eng').glob('*development.docx') if p.stat().st_size==821647]
    with ZipFile(doc) as f:
        y=np.asarray(Image.open(BytesIO(f.read('word/media/image70.png'))).convert('L'))
        assert np.array_equal(x,y)
    # Merge the two sides of the thin pulses. A solid side must be present
    # at each row of the band. This excludes the dashed grid.
    def centers(lo,hi,threshold):
        v=np.minimum(x[lo:hi,36:945],x[lo:hi,37:946]).max(axis=0)
        idx=np.flatnonzero(v<threshold)+36
        return np.array([a.mean()+.5 for a in np.split(idx,np.where(np.diff(idx)>2)[0]+1) if len(a)])
    marks={}
    for name,lo,hi,count in [('grid',176,178,25),('input',13,28,14),('motor',45,60,7),('motor_open',113,134,21)]:
        trials=[centers(lo,hi,t) for t in (70,130,200)]
        assert all(len(s)==count and np.array_equal(s,trials[0]) for s in trials)
        marks[name]=trials[0]
    ticks=marks['grid']
    start,end=marks['input'][[0,-1]]
    span=ticks[-1]-ticks[0]
    period=lambda shift:(end-start+shift)*480/(span-shift)/13
    rate=1000/period(0)
    output=Path('Docs/Audit/Neuron-Models-Comparison/Results/2015')
    def write(name,head,rows):
        with (output/(name+'.csv')).open('w',newline='',encoding='utf-8-sig') as file:
            csv.writer(file).writerows([head.split(),*rows])
    write('Source-Positions','trace index x_px scale_time_ms',[
        [label,j+1,x0,13900+(x0-ticks[0])*480/span] for label,seq in marks.items() for j,x0 in enumerate(seq)])
    write('Source-Scale','image_sha256 manuscript_sha256 grid_span_px input_span_px intervals period_ms lower_ms upper_ms apparent_Hz motor_count open_count',[
        [hashlib.sha256(raster.read_bytes()).hexdigest(),hashlib.sha256(doc.read_bytes()).hexdigest(),span,end-start,13,
         period(0),period(-2),period(2),rate,len(marks['motor']),len(marks['motor_open'])]])
    print('period and bounds in ms',period(0),period(-2),period(2),rate,'Hz')

if __name__=='__main__':evaluate(Path(sys.argv[1]))
