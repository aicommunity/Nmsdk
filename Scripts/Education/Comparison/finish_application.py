"""Verify the Qt console with independent startup INI files and unmodified sample projects."""
from campaign import samples,Path,sys,exe,read,hashlib,load,np
from history import write
import shutil,os,subprocess,psutil
from xml.etree import ElementTree

def test(where):
    result=[]
    for ini,cli in [(True,False),(False,True),(True,True)]:
        for save in [False,True]:
            d=where/('ini%d-cli%d-save%d'%(ini,cli,save))
            run=d/'Bin/Platform/Win'
            run.mkdir(exist_ok=False,parents=True)
            app=run/'NeuroModelerConsole.exe'
            shutil.copyfile(exe,app)
            settings=(exe.parent/'NeuroModelerConsole.ini').read_bytes()
            assert b'ExitAfterCalcFlag' not in settings and b'[General]' in settings
            if ini:settings=settings.replace(b'[General]',b'[General]\r\nExitAfterCalcFlag=1')
            (run/'NeuroModelerConsole.ini').write_bytes(settings)
            for name in ['ClassesDescription.xml']:
                if (exe.parent/name).is_file():shutil.copyfile(exe.parent/name,run/name)
            for name in ['project.ini','Model_00.xml','Parameters_00.xml','Interface.xml']:
                shutil.copyfile(samples/'Article2022/Fig5'/name,d/name)
            flags=['-c',str(d/'project.ini'),'-s','-t','0.4']+['-x']*int(cli)+['-S']*int(save)
            env=dict(os.environ,PATH=str(exe.parent)+os.pathsep+os.environ['PATH'])
            log=d/'console.log'
            with log.open('wb') as stream:
                with subprocess.Popen([str(app),*flags],cwd=run,env=env,stdout=stream,stderr=subprocess.STDOUT,
                                      creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0)) as proc:
                    identity=psutil.Process(proc.pid)
                    stamp=identity.create_time()
                    try:code=proc.wait(timeout=45)
                    except subprocess.TimeoutExpired:
                        if (proc.poll() is None and identity.is_running() and identity.pid==proc.pid
                            and Path(identity.exe()).samefile(app) and identity.create_time()==stamp):
                            proc.terminate()
                            proc.wait()
                        raise
            assert code==0 and b'waiting timed out' not in log.read_bytes(),(code,log)
            history=d/'History.xml'
            saves=len(ElementTree.parse(history).getroot()) if history.is_file() else 0
            assert saves==int(save),(d,saves)
            for f in ['Parameters_00.xml','Model_00.xml']:read(d/f)
            arrays=sorted((d/'StatisticLog').glob('*.Output.txt'))
            assert arrays
            n=len(np.loadtxt(arrays[0],ndmin=2))
            assert n==3200,(d,n)
            result.append([int(ini),int(cli),int(save),code,saves,n,hashlib.sha256(app.read_bytes()).hexdigest()])
            print(result[-1][:-1],flush=True)
    write('Console-Application','exit_ini exit_cli save status save_points samples console_sha256',result)
if __name__=='__main__':test(Path(sys.argv[1]).resolve())
