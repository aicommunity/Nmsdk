"""Verify the developer lab against Example01. No model execution or network required."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from xml.etree import ElementTree as ET
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
FILES = ('project.ini','Model_00.xml','Parameters_00.xml','Interface.xml','README.md')


def require(ok, label):
    if not ok:
        raise ValueError(label)


def source(path):
    if path.is_dir():
        return {name:(path/'Example01'/name).read_bytes() for name in FILES}
    with ZipFile(path) as archive:
        return {name:archive.read('Developer/PulseExample/Example01/'+name) for name in FILES}


def inspect(files):
    # RDK names its first channel <00>, which is not an XML element name.
    ini=ET.fromstring(files['project.ini'].replace(b'<00>',b'<channel>').replace(b'</00>',b'</channel>'))
    for key in ('GlobalTimeStep','DefaultTimeStep'):
        require(ini.findtext('.//'+key)=='1000',key)
    for key in ('Model_00.xml','Parameters_00.xml'):
        root=ET.fromstring(files[key])
        stimulus=root.find('.//Stimulus[@Class="NCoursePulse"]/Parameters')
        recorder=root.find('.//Recorder[@Class="UStatisticDoubleMatrix"]/Parameters')
        require(stimulus is not None and recorder is not None,key)
        for tag in ('Activity','WriteIndexFlag','WriteModelTimeStampFlag'):
            require(recorder.findtext(tag)=='1',tag)
        spec={name:float(stimulus.findtext(name)) for name in
              ('Activity','StartTick','WidthTicks','PeriodTicks','Amplitude')}
        require(spec==dict(Activity=1,StartTick=2,WidthTicks=3,PeriodTicks=8,Amplitude=0.75),key)
        if key=='Model_00.xml':
            link,=root.findall('.//Links/elem')
            require([(node.tag,node.get('Name'),node.text) for node in link]==[
                ('Item','Output','Stimulus'),('Connector','InputMatrixData','Recorder')],'signal link')
    variants={}
    for name,raw in files.items():
        lf=raw.replace(b'\r\n',b'\n')
        variants[name]=[sha256(v).hexdigest() for v in (lf,lf.replace(b'\n',b'\r\n'))]
    return variants


CHECK = r"""
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const {fingerprints:data,guide}=JSON.parse(readFileSync(0,'utf8'));
const m=await import('data:text/javascript;base64,'+readFileSync(process.argv[1]).toString('base64'));
assert.deepEqual(m.example,{S:2,W:3,P:8,A:0.75});
assert.deepEqual(m.inputs,data);
let checks=0;
for(const S of [0,2,7,23,24,2147483647]) for(const P of [1,2,4,8,11])
for(let W=1;W<=P;W++) for(const A of [0,0.75,1]) {
  const shape={S,W,P,A}, levels=Array(24).fill(0);
  for(let first=S;first<24;first+=P) levels.fill(A,first,first+W);
  assert.deepEqual(levels,levels.map((_,k)=>m.sample(shape,k).value));
  checks++;
}
for(const bad of [{S:-1},{S:2147483648},{W:0},{W:3.1},{W:9},{P:0},{P:-1},
                  {P:1.2},{A:-.01},{A:1.01},{A:NaN},{A:Infinity}])
  assert.equal(m.sample({...m.example,...bad},0),null);
for(const value of ['0.75','0,75',' ,75 ']) assert.equal(m.readNumber(value),.75);
for(const value of ['0x10','1e0','NaN','1.2.3','',',','+1'])
  assert(Number.isNaN(m.readNumber(value)));
assert(Number.isNaN(m.readNumber('3.0',true)));
for(const win of [true,false]){
  const steps=m.commands(win);
  assert.equal(steps.length,6);
  assert.match(steps[0],/build-standard01 .*NMSDK_DEVELOPER_EXAMPLE=OFF/);
  assert.match(steps[2],/build-course01 .*NMSDK_DEVELOPER_EXAMPLE=ON .*BUILD_TESTING=OFF -DNMSDK_DEVELOPER_TESTS=ON -DNMSDK_PORTAL_NETWORK=OFF/);
  assert.match(steps[3],/NeuroModeler NeuroModelerConsole CoursePulseShape CoursePulseRegistry/);
  const suffix=win?'.exe':'', path='build-course01/runtime/Release/NeuroModeler';
  assert.equal(steps[5],(win?'python':'python3')+' -B Developer/PulseExample/tests/roundtrip.py --console '+
    path+'Console'+suffix+' --gui '+path+suffix+' --standard build-standard01/runtime/Release/NeuroModelerConsole'+suffix+' --out evidence01');
}
const sha='a'.repeat(64), row=Array(3).fill([0,0,.75,.75,.75,0,0,0]).flat();
const rows=row.map((v,k)=>String(k).padStart(8,'0')+' '+k/1000+' \t'+v+'\t\t');
for(const half of [false,true]) {
  const values=row.map(v=>half?v/2:v);
  const text=rows.join('\r\n').replaceAll('0.75',String(values[2]));
  for(const sample of [text,'\ufeff'+text.replaceAll('.',',')+'\r\n']) {
    assert.deepEqual(m.readSignal(sample),{values});
    assert.equal(m.compareSignal(values,half).first,-1);
    assert.equal(m.compareSignal(values,!half).first,2);
  }
  for(const k of [0,2,5,13,22,23]) {
    const changed=[...values]; changed[k]=k===5?values[2]:0.25;
    const diff=m.compareSignal(changed,half);
    assert.equal(diff.first,k);
    if(k===5) assert.match(diff.message,/границ/);
  }
  const commands=m.installedCommands(!half);
  for(const block of Object.values(commands)) assert(guide.includes('\n'+block+'\n'),'Command differs from InstalledPractice.md');
  assert.match(commands.run,/developer-console/);
  assert.match(commands.gui,/developer-gui/);
  assert.match(commands.half,/NCoursePulse.h/);
  assert(!Object.values(commands).join(' ').toLowerCase().includes('python'));
  assert.deepEqual(m.installedCommands(!half,'0.0.0.20'),commands);
  assert.throws(()=>m.installedCommands(!half,'0.0.0.22'),RangeError);
  const c=m.installedCommands(!half,'0.0.0.21');
  assert.deepEqual(c,m.installedCommands(!half,'manifest'));
  assert.deepEqual(c,m.installedCommands(!half,'0.0.0.24'));
  assert.deepEqual(Object.keys(c),[...Object.keys(commands),'reopen']);
  assert.doesNotMatch(c.gui,/developer-gui/);
  assert.doesNotMatch(c.reopen,/Copy-Item|cp -R/);
  assert.match(c.reopen,/Model02\/project.ini/);
  const all=Object.values(c).join('\n');
  assert.doesNotMatch(all,/[0-9a-f]{64}|python|0\.0\.0\.20/i);
  assert.match(c.check,/SHA-256 из отдельной описи/);
  const before=(str,a,b)=>assert(str.includes(a)&&str.lastIndexOf(a)<str.indexOf(b),a+' must guard '+b);
  const digest=c.check.match(/\[0-9a-fA-F\]\{64\}/);
  assert(digest);
  for(const s of ['0'.repeat(64),'A0bF'.repeat(16),'','a'.repeat(63),'a'.repeat(65),'z'.repeat(64),'a'.repeat(64)+' '])
    assert.equal(new RegExp('^'+digest[0]+'$').test(s),s.length===64&&!s.includes('z'));
  if(!half){
    assert(c.check.includes(String.raw`'\A[0-9a-fA-F]{64}\z'`));
    before(c.check,'-cnotmatch','Get-FileHash');
    before(c.check,'$Actual -ne $Expected','$Expected.ToLowerInvariant()');
    before(c.check,'$Pin = Confirm-CourseFile21 "$Media\\layout.json"',' check --root');
    before(c.check,'$LASTEXITCODE -ne 0','$NmStep21 = 1');
    before(c.run,'Confirm-CourseFile21 $Launcher','& $Launcher');
    before(c.tools,'Confirm-CourseFile21 $Probe','cmake "-DOUTPUT');
    assert.match(c.tools,/CheckDeveloper\.cmake/);
    before(c.gui,'Test-Path','Copy-Item');
    before(c.half,'Set-Location -LiteralPath "$Program','cmake "-DOUTPUT');
    before(c.half,'Set-Location -LiteralPath "$Run/Build/runtime" -ErrorAction Stop','PublicRegistryProbe.exe');
    before(c.shape,"throw 'configure'","cmake --build");
    before(c.shape,"throw 'build'","ctest -C");
    for(const key of ['run','gui','shape','tools','control','half'])
      assert(c[key].startsWith('. {\nif ($NmStep21 -notin '));
  } else {
    assert(c.check.includes('[[ $expected =~ ^[0-9a-fA-F]{64}$ ]] ||'));
    before(c.check,'read -r -p','sha256sum <');
    before(c.check,'sha256sum <','actual%% *');
    before(c.check,'PIN=$(confirm_course_file21 "$MEDIA/Medium/layout.json") &&',' check --root');
    before(c.run,'confirm_course_file21 "$LAUNCHER" >/dev/null &&','"$LAUNCHER" "\u0024{BASE[@]}"');
    before(c.tools,'confirm_course_file21 "$LAB/DeveloperTools.tar.gz" >/dev/null &&','tar -C');
    before(c.tools,'tar -C','"$T" check');
    before(c.gui,'! -L','cp -R');
    assert.match(c.shape,/cd "\$LAB\/Sample01" &&/);
    for(const key of ['run','gui','shape','tools','control','half'])
      assert(c[key].startsWith('{\nif [[ \u0024{NM_STEP21:-} =~ '));
  }
  assert.match(c.run,/developer-console/);
  assert.match(c.reopen,/developer-gui/);
  assert.match(c.half,/NCoursePulse.h/);
}
const half=row.map(x=>x/2);
const pair=m.comparePair(row,half);
assert.deepEqual(pair.differences,[2,3,4,10,11,12,18,19,20]);
assert.deepEqual(pair.timing,[]);
assert.deepEqual(pair.unexpected,[]);
assert.equal(pair.first,2);
assert.throws(()=>m.comparePair(half,row));
assert.throws(()=>m.comparePair(row,half.slice(1)));
assert.match(m.comparePair(row,row).message,/Обе записи совпали/);
const shifted=[...row.slice(1),0];
assert.deepEqual(m.comparePair(row,shifted).timing,[1,4,9,12,17,20]);
for(let k=0;k<24;k++) {
  const values=[...half];values[k]=.25;
  const result=m.comparePair(row,values);
  assert.deepEqual(result.unexpected,[k]);
  assert.equal(result.first,k);
  assert.deepEqual(result.timing,half[k]?[]:[k]);
}
const changes=['','0002 0.002','2 0.002 0.75 1','2 0.002 NaN','2 0.002 0x1','1 0.002 0.75',
               '2.0 0.002 0.75','2 0.002000000002 0.75','2 0.002 -0.5','2 0.002 1.1','2 0.002 0.75\0'];
for(const cell of changes) {
  const changed=[...rows];changed[2]=cell;
  assert.match(m.readSignal(changed.join('\n')).error,/Строка 3/);
}
for(const size of [0,23,25]) assert.match(m.readSignal([...rows,...rows].slice(0,size).join('\n')).error,/24/);
assert.deepEqual(m.readSignal(rows.join('\n').replace('0.002','0.0020000000005')),{values:row});

const report={inputs:{},samples:{save:[...row],console:[...row],designer:[...row]},
  executables:{preflight:sha,save:sha,'invalid-width':sha,console:sha,designer:'b'.repeat(64),missing:'c'.repeat(64)},
  standard:{code:1,missing:'NCoursePulse'},invalid_width:{check_config:0,diagnostic:true,accepted_by_course:false}};
for(const i of [0,1]){
  for(const name in data) report.inputs[name]=data[name][i];
  assert.equal(m.reportProblem(report),'');
}
const bad=[r=>delete r.standard, r=>r.standard.code=0, r=>r.invalid_width.accepted_by_course=true,
  ...[0,1,2].map(code=>r=>{r.invalid_width.diagnostic=false;r.invalid_width.check_config=code;}),
  r=>r.invalid_width.check_config=-1, r=>r.unexpected=true,
  r=>r.inputs['project.ini']=sha, r=>r.executables.designer=sha, r=>r.executables.preflight='',
  r=>r.executables.missing=sha, r=>r.samples.save.pop(), r=>r.samples.designer[2]='0.75',
  r=>delete r.samples.console, r=>r.samples.console[5]=.75, r=>r.samples.save[4]=0];
for(const change of bad){
  const copy=JSON.parse(JSON.stringify(report));change(copy);assert(m.reportProblem(copy),String(change));
}
console.log(JSON.stringify({shapes:checks,invalidShapes:12,series:3,samplesPerSeries:24,rejectedReports:bad.length,pairedMutations:24,signalVariants:2,rejectedSignals:changes.length+3}));
"""


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--node',default='node')
    parser.add_argument('--example',type=Path,default=ROOT/'Developer/PulseExample',
                        help='Directory with Example01 or DeveloperExample01.zip')
    args=parser.parse_args()
    fingerprints=inspect(source(args.example))
    module=ROOT/'App/ResearchPortal/web/course-developer.js'
    guide=(ROOT/'Docs/ResearchPortal/InstalledPractice.md').read_text('utf8').split('## EN')[0]
    subprocess.run([args.node,'--input-type=module','-e',CHECK,str(module)],
                   input=json.dumps(dict(fingerprints=fingerprints,guide=guide)).encode(),check=True)
