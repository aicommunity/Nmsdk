"""Replay existing projects on both consoles, keeping source files and previous traces untouched."""
from neu12_results import *
import shutil

cases=['n02d1/ModGenSyn/8000-1','n02d1/ModGen/8000-1','osc1/Pairs/8000-1',
       'native-iteration/Y2021T200K2/8000/1','native-forced/oldlong/8000/self/1',
       'coupling1/Multistate/8000-1','coupling1/Electric/8000-1',
       'ms-cpp2/Reset_twice/8000-1','profile-long/8000/1']
def compare(base,old,new):
    report=[]
    for i,case in enumerate(cases):
        src=Path('.lab')/case
        with (src/'trace.tsv').open('rb') as f:n=sum(1 for _ in f)-1
        assert n>0
        files=['project.ini','Model_00.xml','Parameters_00.xml','Interface.xml']
        sparse=sum(x.find('Components') is None for x in read(src/'Parameters_00.xml').find('Model/Components'))
        runs=[]
        for label,console in [('before',old),('after',new)]:
            d=base/str(i)/label
            d.mkdir(parents=True)
            for name in files:shutil.copyfile(src/name,d/name)
            for path in read(d/'Model_00.xml').iter('FileName'):
                if path.text:assert Path(path.text).is_file()
            raw=inertia.capture(console,d,n,in_memory=True)
            assert not (d/'console.log').read_bytes().strip()
            runs.append(inertia.checksum(raw))
            del raw
        print(case,n,sparse,runs[0]==runs[1],flush=True)
        report.append([case,n,sparse,*runs,runs[0]==runs[1]])
        record('Legacy','project ticks omitted_children before_sha256 after_sha256 identical',report)
if __name__=='__main__':compare(*(Path(p).resolve() for p in sys.argv[1:]))
