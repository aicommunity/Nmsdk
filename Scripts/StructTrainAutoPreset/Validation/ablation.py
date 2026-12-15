"""Diagnostic factorial check on III. Original files and Release targets stay untouched."""
from pathlib import Path
import re,sys,os,json,subprocess,shutil

def derive():
    graph=Path('build.ninja').read_text(encoding='utf8')
    n=Path('ap.ninja').read_text(encoding='utf8')
    core=Path('../../Libraries/Nmsdk-PulseLib/Core').resolve()
    for f,flag,pattern in [
        ('NPulseSynapse.cpp','AP_SKIP_RESET',r'VSecretionTC=SecretionTC\*TimeStep;\s*VDissociationTC=DissociationTC\*TimeStep;'),
        ('NPulseMembrane.cpp','AP_SKIP_INIT',r'initMembraneChildren\(\*this\);')]:
        src=(core/f).read_text(encoding='utf-8-sig')
        assert len(re.findall(pattern,src))==2
        # Keep the original synaptic Init. Toggle only the added AReset lines.
        at=src.index('bool NPulseSynapse::AReset(') if flag=='AP_SKIP_RESET' else 0
        src=src[:at]+re.sub(pattern,lambda m:'if (!std::getenv("'+flag+'")) { '+m[0]+' }',src[at:])
        Path('Test'+f).write_text('#include <cstdlib>\n'+src,encoding='utf8')
        edge,=[e for e in graph.split('\n\n') if re.search('^build .*'+re.escape(f)+r'\.obj: ',e,re.M)]
        edge='build '+edge.split('\nbuild ')[-1].removeprefix('build ')
        edge=re.sub(r' \|\| [^\n]+','',edge).replace('  INCLUDES = ','  INCLUDES = -I"'+str(core)+'" ')
        n+='\n'+edge.replace(str(core).replace(':','$:')+'\\'+f,'Test'+f)+'\n'
        n=n.replace(f+'.obj','Test'+f+'.obj')
    Path('ablation.ninja').write_text(n.replace('APValidation','APFactors')+'\n',encoding='utf8')

def run():
    from metrics import work,peaks,graphs,identical,rows
    from configs import dest
    from collect import table,out
    b=work/'factors'
    b.mkdir(exist_ok=True)
    env=work/'III/runtime'
    shutil.copyfile('build/win-vs2022-ninja-release-localqt/runtime/Release/APFactors.exe',env/'APFactors.exe')
    shutil.copyfile(env/'APValidation.ini',env/'APFactors.ini')
    data=[]
    for key in ['22','45']:
        src=[work/l/(key+'-B-1') for l in ['I','II','III']]
        for p in src:assert identical(graphs(p)[0],graphs(src[2])[0])
        for skip_reset in [0,1]:
            for skip_init in [0,1]:
                path=b/f'{key}-{skip_reset}{skip_init}'
                shutil.copytree(dest/key/'B',path,dirs_exist_ok=True)
                settings=dict(os.environ,AP_RUN=str(path))
                for flag,skip in [('AP_SKIP_RESET',skip_reset),('AP_SKIP_INIT',skip_init)]:
                    settings.pop(flag,None)
                    if skip:settings[flag]='1'
                subprocess.run([str(env/'APFactors.exe'),'--config',str(path/'project.ini'),'--start-calc',
                                '--calc-time','1.5','--exit-after-calc'],cwd=path,env=settings,check=True,timeout=240)
                assert identical(graphs(src[2])[0],graphs(path)[0])
                r=peaks(path)[1]
                hi=rows(path/'wave.csv')
                diffs=[]
                for p in src:
                    observed=rows(p/'wave.csv')
                    assert len(hi)==len(observed)
                    diffs.append(max(abs(x-y) for a,b in zip(hi,observed) for x,y in zip(a[4:10],b[4:10])))
                if not skip_init and not skip_reset: assert diffs[-1]==0
                data.append(dict(key=key,reset_rates=1-skip_reset,init_children=1-skip_init,peak2=r['a'][1],
                                 t2=r['t'][1],pulses=r['inputs'],error_I=diffs[0],error_II=diffs[1],error_III=diffs[2]))
                print(data[-1],flush=True)
    table(out/'factors.csv',data)

if __name__=='__main__':
    if sys.argv[1]=='derive':derive()
    else:run()

