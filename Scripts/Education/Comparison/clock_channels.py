"""Sequential two-channel release checks on independent IaFMidpoint copies."""
from coarse_gui import Path,execute,sys,samples,np,digest,shutil,table,out,prefix
import re

def prepare(d,mode,which):
    src=samples/'ModelComparison/IaFMidpoint'
    d.mkdir(parents=True)
    for name in ('Interface.xml','README.md'):shutil.copyfile(src/name,d/name)
    text=(src/'project.ini').read_text()
    text=text.replace('<NumEngines>1','<NumEngines>2').replace('<EnginesMode>1','<EnginesMode>'+str(mode))
    original=re.search(r'<00>.*?</00>',text,re.S).group()
    channels=[]
    for i,hz in enumerate((16000,32000)):
        suffix=f'{i:02d}'
        for file in ('Model','Parameters'):
            data=(src/(file+'_00.xml')).read_bytes()
            assert b'>StatisticLog<' in data
            (d/(file+'_'+suffix+'.xml')).write_bytes(data.replace(b'>StatisticLog<',f'>Log{i}<'.encode()))
        block=original.replace('<00>','<'+suffix+'>').replace('</00>','</'+suffix+'>').replace('_00.xml','_'+suffix+'.xml').replace('>8000<',f'>{hz}<')
        if i==which:block=block.replace('<MaxCalculationModelTime>','<FractionalModelTime>1</FractionalModelTime>\n\t\t\t<MaxCalculationModelTime>')
        if i==0:block=block.replace('>0.4<','>0.2<')
        channels.append(block)
    (d/'project.ini').write_text(text.replace(original,'\n\t\t'.join(channels)))

def test(base,app,mode,which):
    d=base/f'{mode}-{which}'
    prepare(d,mode,which)
    records=[]
    for trial in (1,2):
        execute(app,d,['-s','-S','-x'],d/f'run{trial}.log')
        text=(d/'project.ini').read_text(encoding='windows-1251')
        assert f'<EnginesMode>{mode}<' in text
        for i,hz in enumerate((16000,32000)):
            block=re.search(fr'<0{i}>.*?</0{i}>',text,re.S).group()
            precise=i==which
            assert ('<FractionalModelTime>1<' in block)==precise
            stop=.2*(i+1)
            assert float(re.search('<MaxCalculationModelTime>([^<]+)',block)[1])==stop
            folder=d/f'Log{i}'
            a=np.loadtxt(folder/'PGenerator.Output.txt')
            tick=1/hz if precise else (1000000//hz)*1e-6
            count=int(np.ceil(stop/tick-1e-8))
            print(mode,which,trial,i,len(a),count,flush=True)
            assert len(a)==count and np.array_equal(a[:,0],np.arange(count))
            assert np.max(abs(a[:,1]-tick*a[:,0]))<1e-10
            x=np.column_stack([a[:,2],*(np.loadtxt(folder/(k+'.txt'))[:,2:] for k in
                ('NIaF.LTZone.OutputPotential','NIaF.LTZone.Output','IaF.Output'))])
            pair=out/'Sampling/Pair'
            expected=np.loadtxt((pair/'Clock' if precise else pair)/f'{hz}.csv.gz',delimiter=',')
            if precise:expected=expected[:,1:]
            assert np.array_equal(x,expected[:count]),(mode,which,trial,i)
            records.append([mode,which,trial,i,hz,precise,stop,count,a[-1,1],int(x[:,4].sum()),digest(app)])
            folder.rename(d/f'saved-{trial}-{i}')
    return records

if __name__=='__main__':
    base,app=(Path(p).resolve() for p in sys.argv[1:])
    records=[]
    for mode in (1,0):
        for which in (0,1):records.extend(test(base,app,mode,which))
    table(prefix+'Pair/Clock/Channels','mode fractional_channel trial channel Hz fractional limit_s samples last_start_s events exe_sha256',records)
