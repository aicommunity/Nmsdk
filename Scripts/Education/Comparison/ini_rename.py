"""Compare both UIniFile::Rename overloads using complete historical headers."""
import csv
import hashlib
from pathlib import Path
import subprocess as sp
import sys

base = Path(sys.argv[1]).resolve()
base.mkdir()
probe = r'''
#include <map>
#include <sstream>
#include "UIniFile.h"
using Ini=RDK::UIniFile<char>;
int main(){
    using namespace std;
    for(int section : {0,1}) for(int pad : {0,1,4}) for(int gap : {0,2})
    for(int later : {0,1}) for(string replacement : {"x","LongerName"}) {
        string spaces(pad,' '), sep(gap,' ');
        string prefix=later?"[Previous]\nOld=unchanged\n":"";
        auto text=[&](string name,string key){
            return prefix+spaces+"["+name+"]\n"+spaces+key+sep+"="+sep+"1e-9\n[Next]\nOld=other";
        };
        string name=section?replacement:"Target",key=section?"Old":replacement;
        ofstream("input.ini")<<text("Target","Old");
        Ini control;
        if(!control.LoadFromFile("input.ini"))return 5;
        bool original=control("Target","Old","")=="1e-9";
        bool before=(!later || control("Previous","Old","")=="unchanged") && control("Next","Old","")=="other";
        Ini a;
        if(!a.LoadFromFile("input.ini"))return 2;
        bool renamed=section?a.Rename("Target",name):a.Rename("Target","Old",key);
        bool in_memory=a(name,key,"missing")=="1e-9";
        if(!a.SaveToFile("output.ini"))return 3;
        ifstream file("output.ini");
        ostringstream stream;
        stream<<file.rdbuf();
        bool exact=stream.str()==text(name,key);
        Ini b;
        if(!b.LoadFromFile("output.ini"))return 4;
        bool reloaded=b(name,key,"missing")=="1e-9";
        bool absent=!b.Check("Target","Old");
        bool neighbors=(!later || b("Previous","Old","")=="unchanged") && b("Next","Old","")=="other";
        cout<<section<<","<<pad<<","<<gap<<","<<later<<","<<replacement<<","<<original<<","<<before<<","<<renamed<<","
            <<in_memory<<","<<exact<<","<<reloaded<<","<<absent<<","<<neighbors<<endl;
    }
}
'''
rows=[]
for rev in ('f0d6078d0a','52a5132633','29a574885d','f78abae3af49','c346ff7505'):
    repo='.lab/history/Rdk.git' if rev in ('52a5132633','c346ff7505') else 'Rdk'
    header=sp.check_output(['git','-C',repo,'show',rev+':Core/Utilities/UIniFile.h'])
    folder=base/rev
    folder.mkdir()
    (folder/'UIniFile.h').write_bytes(header)
    (folder/'probe.cpp').write_bytes(probe.encode())
    with (folder/'build.log').open('wb') as log:
        sp.run(['cl','/nologo','/std:c++17','/permissive','/Zc:twoPhase-','/EHsc','/utf-8','probe.cpp'],cwd=folder,
               stdout=log,stderr=sp.STDOUT,check=True)
    first,second=[sp.check_output([folder/'probe.exe'],cwd=folder) for _ in range(2)]
    assert first==second and len(first.splitlines())==48
    for line in first.decode().splitlines():
        fields=line.split(',')
        passed=all(v=='1' for v in fields[7:])
        rows.append([rev,*fields,passed,hashlib.sha256(header).hexdigest()])
    print(rev,sum(r[-2] for r in rows[-48:]),flush=True)
with Path('Docs/Audit/Branch-History/Ini-Rename.csv').open('w',encoding='utf8',newline='') as f:
    w=csv.writer(f,lineterminator='\n')
    w.writerow('revision section indent gap later replacement original before_neighbors renamed immediate exact reloaded absent neighbors pass header_sha256'.split())
    w.writerows(rows)
