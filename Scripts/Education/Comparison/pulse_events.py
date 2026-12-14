"""Verify event history separately from sampled level in the real PulseLib graph."""
from registry_lifecycle import make,Path,sys,read,save,exe,execute,hashlib,table,csv,os
from native import setp,xml

def project(d,short,izh):
    make(d)
    m=read(d/'Model_00.xml')
    comp=m.find('Model/Components')
    comp.clear()
    def part(key,kind,**props):
        obj=xml.SubElement(comp,key,Class=kind)
        xml.SubElement(obj,'Parameters')
        setp(obj,**props)
        xml.SubElement(obj,'Components')
    part('Single','NPGenerator',Frequency=100.,PulseLength=.001,Delay=0.)
    part('Multi','NPulseGeneratorMulti',Frequency=100.,PulseLength=.001,PulseCount=2)
    part('Drive','NPGenerator',Frequency=5.,PulseLength=.05,Amplitude=100.,Delay=0.)
    part('Relay','NPulseLTZoneIzhikevich' if izh else 'NPulseLTZoneThreshold',Threshold=.5,ThresholdOff=.5,PulseLength=.001)
    part('Simple','NPSimpleLTZone',MaxFrequency=100.)
    if short:
        for obj in comp:
            if obj.tag!='Drive':setp(obj,AvgInterval=.00325)
    comp.set('Size','5')
    links=m.find('Model/Links')
    del links[:]
    for src,dst in [('Single','Relay'),('Drive','Simple')]:
        edge=xml.SubElement(links,'elem',Type='ULink')
        xml.SubElement(edge,'Item',Type='ULinkSide',Index='-1',Name='Output').text=src
        xml.SubElement(edge,'Connector',Type='ULinkSide',Index='-1',Name='Inputs').text=dst
    if izh:xml.SubElement(edge,'Connector',Type='ULinkSide',Index='-1',Name='Inputs').text='Relay'
    links.set('Size','2')
    save(d/'Model_00.xml',m)
    m.tag='SaveProperties'
    m.find('Model').remove(links)
    save(d/'Parameters_00.xml',m)

def run(base,key):
    d=base/key
    project(d,key.endswith('Short'),'Izh' in key)
    env=dict(os.environ,NMSDK_EDUCATION_PROBE=str(d/'events.tsv'),
             NMSDK_EDUCATION_HZ='2000',NMSDK_EDUCATION_EVENTS='1',NMSDK_EDUCATION_ZONE=str(d/'zone.tsv'))
    if key.startswith('Final'):env['NMSDK_EDUCATION_RESIZE']=str(d/'sizes.tsv')
    execute(exe,d,[],d/'events.log',env)
    (d/'sha').write_text(hashlib.sha256(exe.read_bytes()).hexdigest())

versions=dict(Base='0d5f11094d155268f878f874291c0f004219e93f',
              Partial='f974a152917a38a5542edc0ed1dc45cd672837bc',
              Parallel='1de63d057c5d6cd0287750bfab55b59eba0ea893',
              Current='eec3ad8249890892811b8a1a239f3d41c59b13ac',
              Final='92e54cbb47fc9bad6db71d0314cbaf88f17c64af')

def prepare(repo):
    import subprocess
    for name,rev in versions.items():
        if name=='Final':continue
        store=Path('Libraries/Nmsdk-PulseLib') if name=='Current' else repo
        dst=Path('.lab/eventStudy')/name/'src'
        dst.mkdir(parents=True,exist_ok=False)
        for n in ('NPulseGenerator','NPulseGeneratorMulti','NPulseLTZone','NPulseLTZoneCommon'):
            filename=n+'.cpp'
            data=subprocess.check_output(['git','-C',str(store),'--no-lazy-fetch','show',rev+':Core/'+filename])
            (dst/filename).write_bytes(data)

def expected(stage,signal,mode):
    if stage in ('opened','0_reset','1_reset'):return 0.,[]
    if stage=='disabled' and signal!='Relay':return 0.,[]
    tick=45 if stage=='disabled' else int(stage.split('_')[1])
    constant=signal=='Drive' or (signal=='Relay' and mode=='IzhShort')
    level=(100 if signal=='Drive' else 1) if constant or tick%20<2 else 0
    if stage=='disabled':level=0
    starts=[0] if constant else list(range(0,tick+1,20))
    if mode and signal!='Drive':starts=[x for x in starts if tick-x<=6]
    return level,[x/2000 for x in starts for _ in range(2 if signal=='Multi' else 1)]

def report(base,final):
    raw=[];totals=[];counts=[];levels={};detail=[]
    for name,rev in versions.items():
        for mode in ('','Short','IzhShort'):
            case=mode or 'Long'
            d=(final if name=='Final' else base)/(name+mode)
            sha=(d/'sha').read_text()
            with (d/'events.tsv').open() as f:
                rows=list(csv.reader(f,delimiter='\t'))[1:]
            assert len(rows)==470 and len({(r[0],r[1]) for r in rows})==470
            results={}
            for stage,signal,clock,level,values in rows:
                n,*events=values.split()
                events=list(map(float,events))
                assert int(n)==len(events)
                ref,times=expected(stage,signal,mode)
                assert float(level)==ref,(name,stage,signal,level,ref)
                assert levels.setdefault((mode,stage,signal),(clock,level))==(clock,level)
                matches=events==times
                if name=='Final':assert matches,(name,mode,stage,signal,events,times)
                results[signal,stage]=events
                raw.append([name,case,stage,signal,clock,level,n,' '.join(map(str,events)),' '.join(map(str,times)),matches])
            for signal in ('Single','Multi','Drive','Relay','Simple'):
                tests=[r[-1] for r in raw[-470:] if r[3]==signal]
                totals.append([name,case,signal,len(tests),sum(tests),len(results[signal,'1_reset']),
                               len(results[signal,'0_0']),len(results[signal,'0_9']),len(results[signal,'0_44']),
                               len(results[signal,'disabled']),sha,rev])
                assert all(results[signal,'0_'+str(i)]==results[signal,'1_'+str(i)] for i in range(45))
            if name=='Final':
                with (d/'sizes.tsv').open() as f:
                    resize=list(csv.reader(f,delimiter='\t'))[1:]
                assert [[int(x) for x in r[1:]] for r in resize]==[[i,i,0,i] for i in (3,1,2)]
                counts.extend([case,*r] for r in resize)
                with (d/'zone.tsv').open() as f:
                    detail.extend([case,*r] for r in list(csv.reader(f,delimiter='\t'))[1:])
    table('Results/PulseEvents/Traces','variant test stage signal end_s level count times_s expected_s equal',raw)
    table('Results/PulseEvents/Comparison','variant test signal checks passed after_reset at_zero tick9 tick44 disabled console_sha256 source',totals)
    table('Results/PulseEvents/Resize','test property count columns ready_after_change events_at_zero',counts)
    table('Results/PulseEvents/Relay','test stage field value',detail)
    for name in versions:
        print(name,sum(r[-1] for r in raw if r[0]==name),'/',sum(r[0]==name for r in raw))

if __name__=='__main__':
    dest=Path(sys.argv[1]).resolve()
    if sys.argv[2]=='prepare':prepare(dest)
    elif sys.argv[2]=='report':report(dest,Path(sys.argv[3]).resolve() if len(sys.argv)>3 else dest)
    else:run(dest,sys.argv[2])
