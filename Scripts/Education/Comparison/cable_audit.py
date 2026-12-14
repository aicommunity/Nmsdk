"""Record actual construction attempts in a separate build, without changing simulation inputs."""
from configcheck import projects,Path,read,out,csv,re,sys,exe,execute,os,shutil,write,sp
import hashlib,math

lab=Path('.lab/cable-study')
def prepare():
    lib='Libraries/Nmsdk-PulseLib'
    path='Core/NPulseChannelCable.cpp'
    template=sp.check_output(['git','-C',lib,'--no-lazy-fetch','show','d4ef5c4aea:'+path]).decode()
    if '--parallel' in sys.argv:
        def method(revision):
            text=sp.check_output(['git','-C','.lab/history/Nmsdk-PulseLib.git','--no-lazy-fetch',
                                  'show',revision+':'+path]).decode(errors='replace')
            return re.search(r'bool NPulseChannelCable::SetCalcMode\(.*?^\}',text,re.S|re.M)[0]
        earlier=method('d09de2a7')
        assert ''.join(earlier.split())==''.join(method('0b03edb4').split())
        a=template.index('bool NPulseChannelCable::SetCalcMode')
        b=template.index('\n}',a)+2
        template=template[:a]+earlier+template[b:]
    if '--final' in sys.argv:
        template=(Path(lib)/path).read_text(encoding='utf-8')
        assert 'Select its' in template
    template=template.replace('../../Nmsdk-PulseLib/Core/NPulseMembrane.h','NPulseMembrane.h')
    start=template.index('   if(!(dt.GetData()>0')
    stop=template.index('   {',start)
    term=template[start:stop].strip()[4:-1]
    assert term.startswith('(dt.') and term.endswith(')')
    block=r'''   const bool valid=EXPRESSION;
   if(const char *file=std::getenv("NM_GRID_AUDIT")) {
       std::ofstream out(file,std::ios::app);
       out<<std::setprecision(17)<<GetFullName()<<'\t'<<valid<<'\t'<<TimeStep.GetData()<<'\t'
          <<CalcMode.GetData()<<'\t'<<D.GetData()<<'\t'<<CableMembraneResistance.GetData()<<'\t'
          <<Ri.GetData()<<'\t'<<Rm.GetData()<<'\t'<<Cm.GetData()<<'\t'<<ModelMaxLength.GetData()<<'\t'
          <<dx.GetData()<<'\t'<<dt.GetData()<<'\t'<<spacePoints<<'\t'<<timePoints<<'\n';
   }
   if(!valid)
'''.replace('EXPRESSION',term)
    for method in ['SetD','SetCableMembraneResistance','SetCalcMode','SetRm']:
        pos=template.index('{',template.index('bool NPulseChannelCable::'+method+'('))+1
        trace=r'''
    if(const char *file=std::getenv("NM_GRID_AUDIT")) {
        std::ofstream out(std::string(file)+".properties",std::ios::app);
        out<<std::setprecision(17)<<GetFullName()<<'\t'<<"KEY"<<'\t'<<value<<'\t'
           <<CalcMode.GetData()<<'\t'<<D.GetData()<<'\t'<<CableMembraneResistance.GetData()<<'\t'<<Rm.GetData()<<'\n';
    }
'''.replace('KEY',method)
        template=template[:pos]+trace+template[pos:]
    start=template.index('   if(!(dt.GetData()>0')
    stop=template.index('   {',start)
    buf=('#include <fstream>\n#include <iomanip>\n#include <cstdlib>\n'+template[:start]+block+template[stop:]).encode()
    lab.mkdir(exist_ok=True,parents=True)
    file=lab/'NPulseChannelCable.cpp'
    if file.exists() and file.read_bytes()!=buf:
        assert b'NM_GRID_AUDIT' in file.read_bytes()
    file.write_bytes(buf)

def selected():
    with (out/'Array-Full-Profile.csv').open(encoding='utf-8-sig') as f:items=list(csv.DictReader(f))
    for i,r in enumerate(items):
        if r['invalid_cable_grids']:
            p=Path(r['project'])
            assert p==projects[i]
            yield i,p,r['invalid_cable_grids'].split()

def run(base):
    for i,p,channels in selected():
        d=base/str(i)
        if (d/'verified').exists():
            assert (d/'verified').read_text()==hashlib.sha256(exe.read_bytes()).hexdigest()
            continue
        d.mkdir(exist_ok=False,parents=True)
        for f in (Path('Bin')/p).iterdir():
            if f.is_file() and (f.name.lower()=='project.ini' or f.name.lower().startswith(('model','parameters','interface'))):
                shutil.copyfile(f,d/f.name)
        ini=d/'project.ini'
        data=ini.read_bytes().replace(b'<DebugModeFlag>1',b'<DebugModeFlag>0')
        assert not re.search(rb'([A-Za-z]:[\\/]|[.][.][\\/])',data)
        ini.write_bytes(data)
        env=dict(os.environ,NM_GRID_AUDIT=str(d/'grid.tsv'))
        execute(exe,d,['-s','-t','0.001','-S','-x'],d/'run.log',env)
        rows=(d/'grid.tsv').read_text().splitlines()
        assert rows
        print(i,p.name,len(rows),len(channels),flush=True)
        (d/'verified').write_text(hashlib.sha256(exe.read_bytes()).hexdigest())

def order(d):
    from rest_outputs import project
    project(d,8000,'original')
    file=d/'order.tsv'
    env=dict(os.environ,NMSDK_EDUCATION_PROBE=str(file),
             NMSDK_EDUCATION_HZ='8000',NMSDK_EDUCATION_CABLE='1')
    execute(exe,d,[],d/'console.log',env)
    with file.open() as f:rows=list(csv.reader(f,delimiter='\t'))
    assert len(rows)==49
    print('orders',sum(row[-1]=='1' for row in rows[1:]),'of 48')
    (d/'verified').write_text(hashlib.sha256(exe.read_bytes()).hexdigest())

if __name__=='__main__':
    if sys.argv[1]=='prepare':prepare()
    elif sys.argv[1]=='order':order(Path(sys.argv[2]).resolve())
    else:run(Path(sys.argv[1]).resolve())
