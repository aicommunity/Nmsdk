"""Locate explicit mode-zero graphs in both configuration layers and replay the recorded responses."""
from campaign import read,root,table,Path,np,sys,csv,hashlib
from native import execute
import shutil,subprocess
from collections import Counter

source=Path('Bin/Configs/SpikeSamples/StructTrain')
target='Results/Order/'

def inventory():
    names={r['registration'] for r in csv.DictReader((root/'Native-PulseLib/Model-Variants.csv').open(encoding='utf-8-sig')) if r['class']=='NPulseNeuron'}
    files=[Path('Bin')/p for p in subprocess.check_output(['git','-C','Bin','ls-files','-z','Configs']).decode().split('\0')
           if Path(p).name.lower().startswith(('model','parameters')) and p.lower().endswith('.xml')]
    checks=[];selected=[]
    for p in files:
        status='parsed'
        count=Counter()
        try:m=read(p)
        except Exception as e:status=type(e).__name__
        else:
            for x in m.iter():
                if x.get('Class') not in names:continue
                mode=x.findtext('Parameters/StructureBuildMode')
                count[mode]+=1
                if mode=='0':
                    parts=list(x.find('Components'))
                    selected.append([p.as_posix(),m.getroottree().getpath(x),x.get('Class'),len(parts),
                                     next((i for i,y in enumerate(parts) if y.tag=='Soma1'),-1),
                                     next((i for i,y in enumerate(parts) if y.tag=='LTZone'),-1)])
        checks.append([p.as_posix(),status,count[None],count['0'],count['1'],count['2']])
    table(target+'Scanned','path status unspecified manual uniform vector',checks)
    table(target+'Manual','path node registration children soma1_index zone_index',selected)
    projects={Path(r[0]).parent for r in selected if Path(r[0]).is_relative_to(source)}
    assert projects=={x.parents[1] for x in source.rglob('SelectivityLog/results.csv')}
    print(len(checks),len(selected),len(projects))

def rows(p):
    with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))

def series(base,exe,key,limit=None):
    assert key in ('Start','Final','Compatible')
    sha=hashlib.sha256(exe.read_bytes()).hexdigest()
    for i,existing in enumerate(sorted(source.rglob('SelectivityLog/results.csv'))[:limit]):
        p=existing.parents[1]
        d=base/key/p.relative_to(source)
        if (d/'sha').exists():
            assert (d/'sha').read_text()==sha
            continue
        d.mkdir(parents=True)
        for f in ['Project.ini','Model_00.xml','Parameters_00.xml','Interface.xml']:
            shutil.copyfile(p/f,d/f)
        ini=d/'Project.ini'
        ini.write_bytes(ini.read_bytes().replace(b'<CalculationMode>1<',b'<CalculationMode>3<'))
        execute(exe,d,['-s','-t','18','-x'],d/'run.log')
        result=d/'SelectivityLog/results.csv'
        assert len(rows(result))==len(rows(existing))==8,(p,result)
        (d/'sha').write_text(sha)
        print(key,i+1,p.name,flush=True)

if __name__=='__main__':
    if sys.argv[1]=='scan':inventory()
    elif sys.argv[1]!='report':
        series(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve(),sys.argv[3],int(sys.argv[4]) if len(sys.argv)>4 else None)

def report(base):
    records=[];steps=[]
    for existing in sorted(source.rglob('SelectivityLog/results.csv')):
        p=existing.parents[1]
        name=p.relative_to(source)
        src=rows(existing)
        for key in ['Start','Final']:
            d=base/key/name
            if key=='Start' and not (d/'sha').exists():continue
            data=rows(d/'SelectivityLog/results.csv')
            assert len(src)==len(data)==8
            fields=['neuron_fired','neuron_t_rel','match','ltz_potential_max','soma_amp_0','soma_amp_1','soma_amp_2','soma_amp_3','soma_amp_sum']
            for a,b in zip(src,data):
                assert a.keys()==b.keys()
                assert all(a[k]==b[k] for k in a if k not in fields)
                steps.append([name.as_posix(),key,b['trial'],*[b[k] for k in fields],a==b])
            rec=[name.as_posix(),key,(d/'sha').read_text(),sum(a==b for a,b in zip(src,data))]
            rec.extend(sum(int(t['match']) for t in items) for items in (src,data))
            rec.extend(max(abs(float(a[k])-float(b[k])) for a,b in zip(src,data)) for k in fields[:4])
            times=[abs(float(a['neuron_t_rel'])-float(b['neuron_t_rel'])) for a,b in zip(src,data)
                   if a['neuron_fired']==b['neuron_fired']=='1']
            rec.extend([len(times),max(times,default=None)])
            records.append(rec)
    table(target+'Selectivity','project version console_sha256 identical_rows original_matches run_matches max_fired_delta max_time_field_delta_s max_match_delta max_peak_delta_au paired_firings paired_max_dt_s',records)
    table(target+'Trials','project version trial '+' '.join(fields)+' identical',steps)
    print(Counter((r[1],r[3]) for r in records))

if __name__=='__main__' and sys.argv[1]=='report':report(Path(sys.argv[2]))
