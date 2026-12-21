from joint import *
from analyze import sha,zipfile,old,root
def verify():
    counts=[]
    versions=json.loads((old/'version.json').read_text())['files']
    archive=dst/'joint.zip'
    with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
        for key in keys:
            src=dest/key/'DS'
            ref=root/f'{key}-C-DS'
            base=work/'Joint'
            for variant in ['2','3','1-stock']:
                p=base/f'{key}-A-{variant}'
                meta=json.loads((p/'result.json').read_text())
                assert all(sha(src/file)==digest for file,digest in meta['inputs'].items())
                assert meta['exit']==0
                if variant=='1-stock':
                    assert versions['NeuroModelerConsole.exe']==meta['exe']
                    assert meta['need']=='0' and identical(meta['graph'],graphs(ref)[1])
                else:
                    assert versions['APValidation.exe']==meta['exe']
                    for f in ['graph.csv','iterations.csv','wave.csv','channels.csv']:
                        assert (p/f).read_bytes()==(ref/f).read_bytes(),(key,variant,f)
                counts.append(dict(pattern=key,source=variant,time_s=meta['wall'],exe=meta['exe'],match=1))
                for f in p.iterdir():
                    if f.suffix in ('.csv','.json'):z.write(f,f.relative_to(base))
    table(dst/'verification.csv',counts)
    print(len(counts),'control jobs matched')
if __name__=='__main__':verify()
