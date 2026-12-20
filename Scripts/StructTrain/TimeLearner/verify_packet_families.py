"""Verify forecasts from the frozen C15 reference and native S25 measurements."""
from pathlib import Path
import subprocess
import sys
from .packet_project_reader import read
from .common_temporal_comparison import require
from .open_packet_control import control


def predict(folder,exe,current):
    x=read(folder/'D-S/D-S-train.json')
    observed={}
    txt=''.join(' '.join(map(str,row))+'\n' for row in [x['target'],*x['calibration']])
    for m in ['D-S','D-RC','A-S','A-RC']:
        result=subprocess.run([exe,m],input=txt,text=True,capture_output=True,timeout=240)
        require(result.returncode in (0,2),'forecast')
        observed[m]=dict(line.split(' ',1) for line in result.stdout.splitlines())
    if folder.name=='S25-N':
        raw=subprocess.check_output([current,*map(str,x['target'][1:3]),'--recover'],text=True)
        for line in raw.splitlines():
            i,*v=line.split()
            observed['DA'[int(i)]+'-full']=(dict(refused=' '.join(v[1:])) if v[0]=='error' else
                                           dict(training=f'{v[2]} {v[3]} {v[5]}'))
    return observed


def replay(folder, exe):
    """Fixed-model predictions only after the actual test. No second search."""
    import json
    from .packet_family_study import sealed
    _,d,_=sealed(folder)
    for result in sorted(folder.glob('*/result.json')):
        r=read(result.parent/'training.json')
        require(not r['error'] and 'released' in r,'missing admission')
        model=json.loads(r['model'])
        ref=read(folder/'prediction.json')[r['variant']]
        if r['variant']=='A-full':
            a=model['request']
            require(a['gain']==2.1598832842500046 and a['turn_on']==.019279869369902336,
                    'not a nominal stem')
            fields=[0,*a['delays'],*([86000000]*4)]
        else:
            fields=ref['settings'].split()
        fields.insert(1,model['threshold'])
        inputs=[fields]+[p.ticks for p in d.test]
        text=''.join(' '.join(map(str,row))+'\n' for row in inputs)
        lines=subprocess.check_output([exe,'test'],text=True,input=text,timeout=300).splitlines()
        observed=read(result)['classified']
        require(len(lines)==len(observed)==33,'replay size')
        for p,row,line in zip(d.test,observed,lines):
            onset,peak=line.split()
            spikes=[] if int(onset)<0 else [int(onset)]
            require(row['ticks']==list(p.ticks) and spikes==row['spikes'],'native response')
            if not spikes:
                require(abs(float(peak)-row['peak'])<1e-10,'native maximum')


def verify(root,tmp):
    from .common_temporal_comparison import digest
    for case in ('C14R','C15','S25-N'):
        folder=root/case
        replay(folder,tmp/'packet_baselines')
        require(predict(folder,tmp/'packet_baselines',tmp/'check_packet_stability')
                ==read(folder/'prediction.json'),'forecast changed '+case)
    require(digest(control(root,tmp/'check_packet_nominal'))==digest(read(root/'fit/nominal.json')),
            'C15 diagnostic')
    for exe,out in [('diagnose_packet_families','diagnostics.txt'),('check_packet_lengths','lengths.txt'),
                    ('check_packet_shared','shared.txt')]:
        require(subprocess.check_output([tmp/exe])==(root/'fit'/out).read_bytes(),'diagnostic '+out)


if __name__=='__main__':
    verify(Path(sys.argv[1]),Path(sys.argv[2]).resolve())
