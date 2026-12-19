"""Verify the three mode-6 policies on stock console builds, including XML reload.
Usage: python verify_amplitude.py EXE Prepared/trainer NEW_FOLDER DEFAULT_MODE [cases...]
"""
from pathlib import Path
import sys,shutil,subprocess,re,csv,xml.etree.ElementTree as ET
exe,src,out=map(lambda x:Path(x).resolve(),sys.argv[1:4])
default=int(sys.argv[4])
out.mkdir(parents=True,exist_ok=False)
with (out/'checks.csv').open('w',newline='',encoding='utf8') as stream:
    writer=csv.writer(stream,lineterminator='\n')
    writer.writerow('case cycle mode tolerance limit synapses'.split())
    for case in sys.argv[5:] or ['default','0','1','2','limit']:
        dest=out/case
        shutil.copytree(src,dest)
        limit=3 if case=='limit' else 0
        mode=default if case=='default' else 1 if limit else int(case)
        tolerance=2e-6 if limit else 1e-6
        if case!='default':
            for name in ['Model_00.xml','Parameters_00.xml']:
                f=dest/name
                s=f.read_text(encoding='utf8')
                for k,v,typ in [('AmplitudeNormalizationMode',mode,'int'),
                                ('AmplitudeNormalizationTolerance',tolerance,'double'),
                                ('MaxNormalizationSynapses',limit,'int')]:
                    s=re.sub(fr'<{k} [^>]+>.*?</{k}>','',s)
                    assert s.count('<CalculateMode ')==1
                    s=s.replace('<CalculateMode ',f'<{k} Type="{typ}" PType="257" IoType="17">{v}</{k}>\n<CalculateMode ')
                f.write_text(s,encoding='utf8')
        for cycle in range(2):
            seconds=.02 if cycle else (18 if limit else 36)
            with (dest/f'run{cycle}.log').open('wb') as log:
                subprocess.run([exe,'-c',dest/'project.ini','-s','-t',str(seconds),'-x','-S'],
                              cwd=exe.parent,check=True,stdout=log,stderr=subprocess.STDOUT)
            t=ET.parse(dest/'Model_00.xml')
            assert t.findtext('.//IsNeedToTrain')=='0'
            assert int(t.findtext('.//AmplitudeNormalizationMode'))==mode
            assert float(t.findtext('.//AmplitudeNormalizationTolerance'))==tolerance
            assert int(t.findtext('.//MaxNormalizationSynapses'))==limit
            assert abs(float(t.findtext('.//LTZThreshold'))-.0115)<1e-12
            lengths=list(map(int,t.findtext('.//NumDendriteMembranePartsVec').split()))
            assert lengths==[17,7,20,20,1]
            counts=[sum(x.tag.startswith('ExcSynapse') for x in t.findall(f'.//Dendrite{i}_{n}/Components/*'))
                    for i,n in enumerate(lengths,1)]
            expected=[3,3,3,3,1] if limit else [28,15 if mode==1 else 14,31,31,1]
            assert counts==expected,(case,counts,expected)
            writer.writerow([case,cycle,mode,tolerance,limit,' '.join(map(str,counts))])
            stream.flush()
            print(case,cycle,counts,flush=True)
