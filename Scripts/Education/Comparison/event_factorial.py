"""Independent generator and LT zone changes, compiled into a private console."""
from pathlib import Path
import csv,hashlib,os,re,sys,json,shutil,subprocess as sp
import pulse_events as pulse

sdk=Path.cwd()
build=sdk/'.lab/b'
archive=sdk/'.lab/history/Nmsdk-PulseLib.git'
core=sdk/'Libraries/Nmsdk-PulseLib/Core'
out=sdk/'Docs/Audit/Branch-History'
base=Path(sys.argv[1]).resolve()
runtime=sdk/'.lab/diagnostics/Bin/Platform/Win'
profiles={'Neither':(0,0),'Generator':(1,0),'Zone':(0,1),'Both':(1,1)}
def get(rev,name):
    return sp.check_output(['git','-C',archive,'show',rev+':Core/'+name+'.cpp'])

def compile_all():
    base.mkdir()
    ninja=shutil.which('ninja') or 'C:/Program Files/Microsoft Visual Studio/18/Community/Common7/IDE/CommonExtensions/Microsoft/CMake/Ninja/ninja.exe'
    db=json.loads(sp.check_output([ninja,'-C',build,'-t','compdb','-x']))
    link,=[x['command'] for x in db if 'vs_link_exe' in x['command'] and x['output'].endswith('NeuroModelerConsole.exe')]
    link=link.split(' --manifests  -- ')[1].split(' && ')[0]
    def invoke(tool,name,args):
        rsp=base/(name+'.rsp')
        rsp.write_text(args[args.index(' '):],encoding='utf8')
        with (base/(name+'.log')).open('wb') as f:
            sp.run([tool,'@'+str(rsp)],cwd=build,stdout=f,stderr=sp.STDOUT,check=True)
    objects={}
    for name in ['main','NPulseLibrary','NPulseGenerator','NPulseGeneratorMulti','NPulseLTZone','NPulseLTZoneCommon']:
        src=(sdk/'App/NeuroModelerConsole' if name=='main' else core)/(name+'.cpp')
        cmd,=[r['command'] for r in db if r['command'].endswith(str(src))]
        args=cmd.split(' /showIncludes')[0]
        if name=='main':args+=' /DNMSDK_EDUCATION_TEST'
        else:args+=' /DNMSDK_HISTORICAL_PULSE_GENERATOR /I'+str(core)
        for flag in range(2 if name in ('NPulseGeneratorMulti','NPulseLTZoneCommon') else 1):
            key=name+str(flag)
            target=base/(key+'.obj')
            if name not in ('main','NPulseLibrary'):
                old=get('d9b6d1529a^',name)
                new=get('1de63d057c',name)
                if name=='NPulseGeneratorMulti':
                    assert new==get('1de63d057c^',name)
                    assert new==get('d9b6d1529a',name) and new!=old
                elif name=='NPulseLTZoneCommon':
                    assert old==get('1de63d057c^',name) and old==get('d9b6d1529a',name) and new!=old
                else:assert old==new
                src=base/(key+'.cpp')
                data=new if flag else old
                if name=='NPulseGenerator':
                    # Current public header adds one mandatory property.
                    anchor=b'AvgInterval("AvgInterval",this),'
                    assert data.count(anchor)==data.count(b'AvgInterval=5;')==1
                    data=data.replace(anchor,anchor+b' UseLegacyPulsePause("UseLegacyPulsePause",this),')
                    data=data.replace(b'AvgInterval=5;',b'AvgInterval=5; UseLegacyPulsePause=false;')
                src.write_bytes(data)
            invoke('cl',key,args+' /Fo'+str(target)+' /c '+str(src))
            objects[name,flag]=target
    for name,(gen,zone) in profiles.items():
        dest=base/name
        extra=[p for (n,f),p in objects.items() if n!='main' and f=={'NPulseGeneratorMulti':gen,'NPulseLTZoneCommon':zone}.get(n,0)]
        args=re.sub(r'\S+\\main\.cpp\.obj',lambda m:' '.join(map(str,[objects['main',0],*extra])),link)
        assert str(objects['main',0]) in args
        args=re.sub(r'/(out|pdb|implib):\S+',lambda m:'/'+m[1]+':'+str(dest)+'.'+dict(out='exe',pdb='pdb',implib='lib')[m[1]],args)
        invoke('link',name,args)

def run():
    results=[]
    for name in profiles:
        pulse.exe=runtime/(base.name+name+'Console.exe')
        assert not pulse.exe.exists()
        shutil.copyfile(base/(name+'.exe'),pulse.exe)
        for mode in ('','Short','IzhShort'):
            key=name+mode
            for trial in ['first','second']:
                pulse.run(base/trial,key)
            path=base/'first'/key
            for f in ['events.tsv','zone.tsv','sha']:
                assert (path/f).read_bytes()==(base/'second'/key/f).read_bytes()
            with (path/'events.tsv').open() as f:
                rows=list(csv.reader(f,delimiter='\t'))[1:]
            assert len(rows)==470 and len({(r[0],r[1]) for r in rows})==470
            for stage,signal,clock,level,values in rows:
                n,*events=values.split()
                events=list(map(float,events))
                ref,times=pulse.expected(stage,signal,mode)
                assert float(level)==ref and int(n)==len(events)
                results.append([name,mode or 'Long',stage,signal,clock,level,n,' '.join(map(str,events)),
                                ' '.join(map(str,times)),events==times,(path/'sha').read_text()])
        print(name,sum(r[-2] for r in results[-1410:]),flush=True)
    with (out/'Event-Factorial.csv').open('w',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,lineterminator='\n')
        writer.writerow('variant test stage signal end_s level count times_s expected_s equal console_sha256'.split())
        writer.writerows(results)

if __name__=='__main__':
    if sys.argv[2]=='build':compile_all()
    else:run()
