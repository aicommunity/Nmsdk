// Optional developer lab. No writes to the researcher workbook or requests to the dispatcher.
export const example = {S:2,W:3,P:8,A:0.75};
const defaults = {S:0,W:1,P:4,A:1};
const labels = {S:'StartTick',W:'WidthTicks',P:'PeriodTicks',A:'Amplitude'};
const ticks = 24;
const fmt = x=>String(x).replace('.',',');
export function readNumber(raw,integer=false) {
  const s=raw.trim();
  if(!(integer?/^\d+$/:/^(?:\d+(?:[.,]\d+)?|[.,]\d+)$/).test(s)) return NaN;
  const n=Number(s.replace(',','.'));
  return Number.isFinite(n) && (!integer || Number.isSafeInteger(n)) ? n : NaN;
}
export function problem({S,W,P,A}) {
  const count=x=>Number.isInteger(x) && x<=2147483647;
  if(!count(S) || S<0) return 'StartTick задаёт целый номер такта от 0 до 2 147 483 647.';
  if(!count(P) || P<1) return 'PeriodTicks должен быть целым от 1 до 2 147 483 647. Нулевой период не допускает вычисления остатка.';
  if(!count(W) || W<1 || W>P) return 'WidthTicks должен быть целым от 1 до PeriodTicks включительно. Уменьшите ширину или увеличьте период.';
  if(!Number.isFinite(A) || A<0 || A>1) return 'Amplitude задаётся числом от 0 до 1. Для дробной части используйте точку или запятую.';
  return '';
}
export function sample(shape,k) {
  if(problem(shape) || !Number.isSafeInteger(k) || k<0) return null;
  const {S,W,P,A}=shape;
  const phase=k<S?null:(k-S)%P;
  return {phase,value:phase!==null && phase<W?A:0};
}

// Fingerprints of the distributed Example01 inputs, with either LF or CRLF line endings.
export const inputs =
{
  "Interface.xml": [
    "3170df51b32416a9fad1e4f0f77117c6335a96058906c36e8ac88fb1250ee34e",
    "fd1638d8ac9076df9b7965f98ac3ac6ce57643340ccb987a93bd582545cb1bf5"
  ],
  "Model_00.xml": [
    "e423f3f537a04adc822d7f424ea32668892bd5e894e2b11009b27e8134684dcb",
    "74d156ceb17d1af98479d410dd7d32e803ad3f5396dfb2d06f6735d9ab8656a8"
  ],
  "Parameters_00.xml": [
    "3cec599f4e1f88d3a818ab316ec861f8cf6b2b0dfcad1746e47140b3e1eba859",
    "ef7dacc7510118b7eaeca228515f451ba72c5c0d8dee41230372a297ff9afa76"
  ],
  "project.ini": [
    "d5c0199bc7a8291cc463ead7f30ac746a3643431242b61bc582081adcc3b37dd",
    "945568918343e7aa65ae9ee445cfd3839b25bc44f079a999ca88ff0f723c8b26"
  ],
  "README.md": [
    "bf714a4cbac11e01f71a704a5d7d42ee8d3bd8f8134d8b05a0f5ad1257c39e4f",
    "019079779e8e1681f15a5e231345c5187c87df925f0e0343e5e631bd723a8984"
  ]
};

const keys=(obj,names)=>obj!==null && typeof obj==='object' && !Array.isArray(obj) &&
  Object.keys(obj).length===names.length && names.every(name=>Object.hasOwn(obj,name));
const stages=['save','console','designer'];
const names=['сохранение','повтор в консоли','повтор в окне'];
const on=new Set([2,3,4,10,11,12,18,19,20]);

// The installed recorder exports tick, start time in seconds and output.
// Keep the reference intervals independent of the model used by the interactive simulator.
export function readSignal(text) {
  const clean=text.trim(), rows=clean?clean.split(/\r?\n/):[];
  if(rows.length!==ticks) return {error:'Нужны ровно 24 строки. Получено '+rows.length+'. Сбросьте модель и выполните 24 такта.'};
  const values=[];
  for(const [k,line] of rows.entries()) {
    const cells=line.trim().split(/[ \t]+/);
    const where='Строка '+(k+1)+'. ';
    if(cells.length!==3) return {error:where+'Нужны три столбца — номер такта, время в секундах и выход.'};
    if(readNumber(cells[0],true)!==k) return {error:where+'Ожидается номер такта '+k+'. Проверьте порядок и начало записи.'};
    const time=readNumber(cells[1]), value=readNumber(cells[2]);
    if(!Number.isFinite(time) || Math.abs(time-k/1000)>1e-12)
      return {error:where+'Такт '+k+' должен начаться в '+fmt(k/1000)+' с. Проверьте частоту 1 000 Гц.'};
    if(!Number.isFinite(value) || value>1)
      return {error:where+'Ожидается число от 0 до 1 в столбце выхода.'};
    values.push(value);
  }
  return {values};
}

export function compareSignal(values,half) {
  const level=half?0.375:0.75;
  const expected=values.map((_,k)=>on.has(k)?level:0);
  const first=values.findIndex((v,k)=>v!==expected[k]);
  if(first<0) return {expected,first,message:'Совпали все 24 отсчёта. Уровень '+fmt(level)+' на тактах 2–4, 10–12 и 18–20. На остальных 15 тактах выход нулевой.'};
  let hint='Сверьте свойства источника и сброс счётчика.';
  if(values.every((v,k)=>v===(on.has(k)?(half?0.75:0.375):0)))
    hint='Ряд совпадает с другим вариантом. Проверьте, какую программу вы запустили и какой вариант выбрали.';
  else if(first===5 && values[first]===level)
    hint='Проверьте правую границу. При ширине 3 остаток 3 уже соответствует паузе.';
  return {expected,first,message:'Первое расхождение на такте '+first+'. Получено '+fmt(values[first])+', ожидается '+fmt(expected[first])+'. '+hint};
}

// Both files have already passed the tick and time checks in readSignal.
// Compare the second recording to the actual control, without generating a waveform.
export function comparePair(control,changed) {
  if(control.length!==ticks || changed.length!==ticks || compareSignal(control,false).first!==-1)
    throw new Error('Example01 requires a verified 24-tick control');
  const differences=[], timing=[], unexpected=[];
  control.forEach((value,k)=>{
    if(changed[k]!==value) differences.push(k);
    if((changed[k]===0)!==(value===0)) timing.push(k);
    if(changed[k]!==value/2) unexpected.push(k);
  });
  const first=unexpected[0]??differences[0]??0;
  let message;
  if(!unexpected.length)
    message='Изменились '+differences.length+' из 24 отсчётов. Первое отличие на такте '+first+'. На всех активных тактах выход уменьшился вдвое. Границы трёх импульсов совпали.';
  else if(!differences.length)
    message='Обе записи совпали. На такте '+first+' уровень остался '+fmt(control[first])+'. Проверьте, что второй файл получен из Half01.';
  else if(timing.length)
    message='Различается набор активных тактов. Проверьте такты '+timing.join(', ')+'. Первое отклонение от половины исходного уровня на такте '+first+'. Сверьте задержку, ширину, период и сброс.';
  else
    message='Границы импульсов совпали. На такте '+first+' получено '+fmt(changed[first])+', половина исходного уровня равна '+fmt(control[first]/2)+'. Сверьте множитель и Amplitude.';
  return {differences,timing,unexpected,first,message};
}

export function reportProblem(report) {
  if(!keys(report,['inputs','executables','samples','standard','invalid_width']))
    return 'Нужен полный summary.json после запуска с параметром --standard.';
  const files=Object.keys(inputs);
  if(!keys(report.inputs,files)) return 'В протоколе нужны пять исходных файлов Example01.';
  for(const name of files)
    if(!inputs[name].includes(report.inputs[name])) return 'Отличается контрольная сумма исходного файла '+name+'.';
  const exe=report.executables;
  if(!keys(exe,['preflight','invalid-width','missing',...stages]) ||
     Object.values(exe).some(v=>typeof v!=='string' || !/^[a-f0-9]{64}$/.test(v)) ||
     !['preflight','invalid-width','save'].every(k=>exe[k]===exe.console) ||
     new Set([exe.console,exe.missing,exe.designer]).size!==3)
    return 'Проверьте контрольные суммы трёх разных программ. Учебная консоль должна оставаться одной и той же на четырёх шагах.';
  const bad=report.invalid_width, absent=report.standard;
  if(!keys(absent,['code','missing']) || absent.code!==1 || absent.missing!=='NCoursePulse')
    return 'В обычной сборке ожидается отказ загрузки из-за отсутствия NCoursePulse с кодом 1.';
  if(!keys(bad,['check_config','diagnostic','accepted_by_course']) || ![0,1,2].includes(bad.check_config) ||
     typeof bad.diagnostic!=='boolean' || bad.accepted_by_course!==false)
    return 'Требуется отрицательная проверка ширины. Пример с шириной больше периода принимать нельзя.';
  if(!bad.diagnostic) return 'Нет сообщения о недопустимой ширине. Код '+bad.check_config+' сам по себе не указывает причину. В invalid-width/log.txt найдите «WidthTicks must be in [1,PeriodTicks]». Проверьте Build и Reset отдельно.';
  if(!keys(report.samples,stages)) return 'Нужны три ряда отсчётов для сохранения и повторного чтения.';
  for(const [i,key] of stages.entries()) {
    const row=report.samples[key];
    if(!Array.isArray(row) || row.length!==ticks) return 'Этап «'+names[i]+'» должен содержать 24 отсчёта.';
    for(let k=0;k<ticks;k++) {
      const expected=on.has(k)?0.75:0;
      if(row[k]!==expected) return 'Этап «'+names[i]+'», такт '+k+'. Ожидается '+fmt(expected)+'.';
    }
  }
  return '';
}

export function commands(windows) {
  const exe=windows?'.exe':'', py=windows?'python':'python3';
  const base='cmake -S . -B build-';
  const setup=' -G Ninja -DCMAKE_BUILD_TYPE=Release -DNMSDK_DEVELOPER_EXAMPLE=';
  const options=' -DNMSDK_DEPLOY_GUI_TO_BIN=OFF -DNMSDK_CONTROL_TEST=OFF -DNMSDK_EDUCATION_TEST=OFF';
  const app='build-course01/runtime/Release/NeuroModeler';
  return [
    base+'standard01'+setup+'OFF -DBUILD_TESTING=OFF'+options,
    'cmake --build build-standard01 --target NeuroModelerConsole --parallel 2',
    base+'course01'+setup+'ON -DBUILD_TESTING=OFF -DNMSDK_DEVELOPER_TESTS=ON -DNMSDK_PORTAL_NETWORK=OFF'+options,
    'cmake --build build-course01 --target NeuroModeler NeuroModelerConsole CoursePulseShape CoursePulseRegistry --parallel 2',
    'ctest --test-dir build-course01 -C Release -R "^Developer[.]CoursePulse[.]" --output-on-failure',
    py+' -B Developer/PulseExample/tests/roundtrip.py --console '+app+'Console'+exe+
      ' --gui '+app+exe+' --standard build-standard01/runtime/Release/NeuroModelerConsole'+exe+' --out evidence01'
  ];
}

// The approved hash comes from a separate inventory. The file is only the comparison target.
const verify21Win=String.raw`function Confirm-CourseFile21([string]$Path) {
    $Expected = Read-Host "SHA-256 из отдельной описи для $Path"
    if ($Expected -cnotmatch '\A[0-9a-fA-F]{64}\z') { throw 'SHA-256' }
    $Actual = (Get-FileHash -LiteralPath $Path -Algorithm SHA256 -ErrorAction Stop).Hash
    if ($Actual -ne $Expected) { throw "SHA-256 $Path" }
    $Expected.ToLowerInvariant()
}`;
const verify21Linux=`confirm_course_file21() {
  local expected actual
  IFS= read -r -p "SHA-256 из отдельной описи для $1: " expected || return 1
  [[ $expected =~ ^[0-9a-fA-F]{64}$ ]] || { echo 'SHA-256' >&2; return 1; }
  actual=$(sha256sum < "$1") || return 1
  [[ \${actual%% *} == "\${expected,,}" ]] || { echo "SHA-256 $1" >&2; return 1; }
  printf '%s' "\${expected,,}"
}`;

// Group pasted commands. Failed validation clears permission to continue in that terminal.
function steps21(win,commands) {
  const wrap=(key,allowed,next)=>{
    const text=commands[key];
    if(win) {
      const guard=allowed?`if ($NmStep21 -notin @(${allowed.join(',')})) { throw 'Проверьте предыдущий шаг практикума' }\n`:'';
      commands[key]=`. {\n${guard}${next?'$NmStep21 = 0\n':''}${text}${next?'\n$NmStep21 = '+next:''}\n}`;
    } else {
      const guard=allowed?`if [[ \${NM_STEP21:-} =~ ^[${allowed.join('')}]$ ]]; then\n`:'';
      commands[key]=`{\n${guard}${next?'NM_STEP21=0\n':''}${text}${next?' &&\n  NM_STEP21='+next:''}${allowed?'\nelse\n  echo "Проверьте предыдущий шаг практикума" >&2\n  false\nfi':''}\n}`;
    }
  };
  wrap('check',null,1);
  wrap('run',[1],2);
  for(const key of ['gui','reopen','shape']) wrap(key,[2,3,4]);
  wrap('tools',[2],3);
  wrap('control',[3],4);
  wrap('half',[4]);
  return commands;
}

export function repeatBoundary(win) {
  return win?`& {
    $ErrorActionPreference = 'Stop'
    cmake --build . --config Release --clean-first
    if ($LASTEXITCODE -ne 0) { throw 'build' }
    ctest -C Release --output-on-failure
    Write-Output "CTest = $LASTEXITCODE"
}`:`cmake --build . --config Release --clean-first &&
  (result=0; ctest -C Release --output-on-failure || result=$?; echo "CTest = $result"; exit "$result")`;
}

export function offlineBoundary(restored) {
  return `[[ \${NM_STEP21:-} == 3 ]] &&
  "$T" shape "$PROGRAM" "$LAB/Shape0${restored?3:2}" "$LAB/Sample01/PulseShape.h"`;
}

// Terminal recipes only. The original guide stays byte-identical by default.
export function installedCommands(win,version='0.0.0.20') {
  if(!['0.0.0.20','0.0.0.21','0.0.0.24','manifest'].includes(version)) throw new RangeError('Developer version');
  const current=version!=='0.0.0.20';
  const commands={
    check:win?`$NM = "$HOME\\NeuroModeler"
$Media = 'C:\\Lab\\Full'
$Data = "$HOME\\NeuroModelerData"
$Lab = 'C:/Lab/Practice01'
${current?verify21Win+'\n$Pin = Confirm-CourseFile21 "$Media\\layout.json"':"$Pin = '101b4f75dade23f27d7fa0572a9d3c9fd4fe9dcbf3b6f37ad811c01d5ce48047'"}
& "$Media\\NeuroModelerSetup.exe" check --root $NM --target win-x64-qt5 --approved $Pin --json${current?"\nif ($LASTEXITCODE -ne 0) { throw 'check' }":''}`:`NM="$HOME/NeuroModeler"
MEDIA="$HOME/Full"
DATA="$HOME/NeuroModelerData"
LAB="$HOME/Practice01"
${current?verify21Linux+'\nPIN=$(confirm_course_file21 "$MEDIA/Medium/layout.json") &&':'PIN=dcd9a0ae46441eefff4e86e39c4f7769393f161dd90897ccc56db0a692661eb6'}
"$MEDIA/StartNeuroModeler" check --root "$NM" --target linux-x64-qt6 --approved "$PIN" --json`,
    run:win?`$ID = Read-Host 'activation'
if ($ID -cnotmatch '^[0-9a-f]{64}d$') { throw 'activation' }
$Program = "$NM\\versions\\$ID\\program"
$Launcher = "$NM\\NeuroModelerLauncher.exe"
if (!(Test-Path -LiteralPath $Launcher)) { $Launcher = "$Program\\NeuroModelerLauncher.exe" }
${current?'$null = Confirm-CourseFile21 $Launcher':`if ((Get-FileHash -LiteralPath $Launcher -Algorithm SHA256).Hash -ne
    'fa5c2de6f8c0685b413f1afbac26d6e3e11086d9f456abc54df74c96150d5d48') { throw 'Launcher SHA-256' }`}
$Base = @('--root',$NM,'--data',$Data,'--target','win-x64-qt5',
          '--approved',$Pin,'--edition','developer','--activation',$ID)
New-Item -ItemType Directory -Path $Lab -ErrorAction Stop | Out-Null
Copy-Item "$Program\\Developer\\PulseExample" "$Lab/Sample01" -Recurse -ErrorAction Stop
Copy-Item "$Lab/Sample01/Example01" "$Lab/Model01" -Recurse -ErrorAction Stop
$Config = "$Lab/Model01/project.ini"
& $Launcher @Base developer-console '--' --check-config $Config
if ($LASTEXITCODE -ne 0) { throw 'check-config' }
& $Launcher @Base developer-console '--' --config $Config --start-calc --calc-time 0.024 --exit-after-calc
if ($LASTEXITCODE -ne 0) { throw 'calculation' }
Get-Content "$Lab/Model01/StatisticLog/Stimulus.Output.txt"`:`read -r -p 'activation: ' ID
PROGRAM="$NM/versions/$ID/program"
LAUNCHER="$NM/NeuroModelerLauncher"
if [ ! -f "$LAUNCHER" ]; then LAUNCHER="$PROGRAM/NeuroModelerLauncher"; fi
BASE=(--root "$NM" --data "$DATA" --target linux-x64-qt6
      --approved "$PIN" --edition developer --activation "$ID")
[[ $ID =~ ^[0-9a-f]{64}d$ ]] &&
  ${current?'confirm_course_file21 "$LAUNCHER" >/dev/null &&':`printf '%s  %s\\n' 9c624138b85abf7e181d25c38c7764d5bfc33148728de24b732aecbe2cf979d9 "$LAUNCHER" |
  sha256sum -c - &&`}
  mkdir -m 700 "$LAB" &&
  cp -R "$PROGRAM/Developer/PulseExample" "$LAB/Sample01" &&
  cp -R "$LAB/Sample01/Example01" "$LAB/Model01" &&
  CONFIG="$LAB/Model01/project.ini" &&
  "$LAUNCHER" "\${BASE[@]}" developer-console -- --check-config "$CONFIG" &&
  "$LAUNCHER" "\${BASE[@]}" developer-console -- --config "$CONFIG" --start-calc --calc-time 0.024 --exit-after-calc &&
  cat "$LAB/Model01/StatisticLog/Stimulus.Output.txt"`,
    gui:win?`Copy-Item "$Lab/Sample01/Example01" "$Lab/Model02" -Recurse -ErrorAction Stop
& $Launcher @Base developer-gui '--' --scenario designer --config "$Lab/Model02/project.ini"`:`cp -R "$LAB/Sample01/Example01" "$LAB/Model02" &&
  "$LAUNCHER" "\${BASE[@]}" developer-gui -- --scenario designer --config "$LAB/Model02/project.ini"`,
    shape:`cd "$LAB/Sample01"
cmake -S . -B build01 -DCMAKE_BUILD_TYPE=Release
cmake --build build01 --config Release
cd build01
ctest -C Release --output-on-failure`,
    tools:current?(win?`$Probe = "$Lab/CheckDeveloper.cmake"
$null = Confirm-CourseFile21 $Probe
cmake "-DOUTPUT=$Lab/Check01" -P $Probe
if ($LASTEXITCODE -ne 0) { throw 'CheckDeveloper' }`:`T="$LAB/DeveloperTools/BuildDeveloper"
confirm_course_file21 "$LAB/DeveloperTools.tar.gz" >/dev/null &&
  [[ ! -e "$LAB/DeveloperTools" && ! -L "$LAB/DeveloperTools" ]] &&
  tar -C "$LAB" -xzf "$LAB/DeveloperTools.tar.gz" &&
  "$T" check "$PROGRAM" "$LAB/Check01" &&
  "$T" shape "$PROGRAM" "$LAB/Shape01"`):win?`cmake '-DOUTPUT=C:/Lab/Check01' -P CheckDeveloper.cmake`:`cd "$LAB"
printf '%s  %s\\n' 1feca2901e7de2fe42d9a5c3e7f8c3d0006dd8723bbdb422a19cfcf38e44e507 DeveloperTools.tar.gz |
  sha256sum -c - &&
  tar -xzf DeveloperTools.tar.gz
T="$LAB/DeveloperTools/BuildDeveloper"
"$T" check "$PROGRAM" "$LAB/Check01"
"$T" shape "$PROGRAM" "$LAB/Shape01"`,
    control:win?`Set-Location "$Program\\Developer\\Rebuild"${current?' -ErrorAction Stop':''}
cmake -DCHECK_ONLY=ON -P Build.cmake${current?"\nif ($LASTEXITCODE -ne 0) { throw 'check' }":''}
cmake "-DOUTPUT=$Lab/Control01" -P Build.cmake${current?"\nif ($LASTEXITCODE -ne 0) { throw 'control' }":''}
Copy-Item "$Program\\Developer\\PulseExample\\NCoursePulse.h" "$Lab/NCoursePulse.h" -ErrorAction Stop`:`"$T" build "$PROGRAM" "$LAB/Control01"${current?' &&':''}
cp "$PROGRAM/Developer/PulseExample/NCoursePulse.h" "$LAB/NCoursePulse.h"`,
    half:win?`${current?'Set-Location -LiteralPath "$Program\\Developer\\Rebuild" -ErrorAction Stop\n':''}cmake "-DOUTPUT=$Lab/Half01" "-DCOMPONENT=$Lab/NCoursePulse.h" -P Build.cmake${current?"\nif ($LASTEXITCODE -ne 0) { throw 'half' }":''}
foreach ($Mode in 'Control01','Half01') {
    $Run = "$Lab/$Mode"
    Set-Location ${current?'-LiteralPath ':''}"$Run/Build/runtime"${current?' -ErrorAction Stop':''}
    .\\PublicRegistryProbe.exe ..\\..\\Kit\\Assets
    if ($LASTEXITCODE -ne 0) { throw 'probe' }
    Copy-Item "$Run/Build/Example01" "$Run/Model01" -Recurse -ErrorAction Stop
    $Cfg = "$Run/Model01/project.ini"
    .\\NeuroModelerConsole.exe --check-config $Cfg
    if ($LASTEXITCODE -ne 0) { throw 'check-config' }
    .\\NeuroModelerConsole.exe --config $Cfg --start-calc --calc-time 0.024 --exit-after-calc --save-project
    if ($LASTEXITCODE -ne 0) { throw 'calculation' }
    Get-Content "$Run/Model01/StatisticLog/Stimulus.Output.txt"
}`:`"$T" build "$PROGRAM" "$LAB/Half01" "$LAB/NCoursePulse.h"${current?' &&':''}
(
  set -e
  for mode in Control01 Half01; do
    run="$LAB/$mode/Run01"
    "$run/RunDeveloper" probe
    cp -R "$run/Build/Example01" "$LAB/$mode/Model01"
    cfg="$LAB/$mode/Model01/project.ini"
    "$run/RunDeveloper" console --check-config "$cfg"
    "$run/RunDeveloper" console --config "$cfg" --start-calc --calc-time 0.024 --exit-after-calc --save-project
    cat "$LAB/$mode/Model01/StatisticLog/Stimulus.Output.txt"
  done
)`,
  };
  if(!current) return commands;
  commands.gui=win?`if (Test-Path -LiteralPath "$Lab/Model02" -ErrorAction Stop) { throw 'Model02' }
Copy-Item "$Lab/Sample01/Example01" "$Lab/Model02" -Recurse -ErrorAction Stop`:
    `if [[ ! -e "$LAB/Model02" && ! -L "$LAB/Model02" ]]; then
  cp -R "$LAB/Sample01/Example01" "$LAB/Model02"
else
  echo "Model02 уже существует. Для открытия используйте следующий блок." >&2
  false
fi`;
  commands.reopen=win?`if (!(Test-Path -LiteralPath "$Lab/Model02/project.ini" -PathType Leaf)) { throw 'Model02' }
& $Launcher @Base developer-gui '--' --scenario designer --config "$Lab/Model02/project.ini"`:
    `if [[ -f "$LAB/Model02/project.ini" ]]; then
  "$LAUNCHER" "\${BASE[@]}" developer-gui -- --scenario designer --config "$LAB/Model02/project.ini"
else
  echo "Проверьте Model02/project.ini" >&2
  false
fi`;
  commands.shape=win?`Set-Location -LiteralPath "$Lab/Sample01" -ErrorAction Stop
cmake -S . -B build01 -DCMAKE_BUILD_TYPE=Release
if ($LASTEXITCODE -ne 0) { throw 'configure' }
cmake --build build01 --config Release
if ($LASTEXITCODE -ne 0) { throw 'build' }
Set-Location -LiteralPath build01 -ErrorAction Stop
ctest -C Release --output-on-failure`:`cd "$LAB/Sample01" &&
  cmake -S . -B build01 -DCMAKE_BUILD_TYPE=Release &&
  cmake --build build01 --config Release &&
  cd build01 &&
  ctest -C Release --output-on-failure`;
  return steps21(win,commands);
}

export function developer({el,attr,p,article,button,link,heading,fold,status,muted}) {
  const h=t=>heading(2,t), code=t=>el('code','',t), bold=t=>el('strong','',t);
  const title=(i,t)=>el('p','cr-eyebrow',i+'  /  '+t);
  const row=(...nodes)=>el('div','cr-row',...nodes);
  const choice=(id,label,fn)=>attr(button(label,'quiet',fn),id);
  const result=(box,ok,text)=>{
    if(ok===null) box.removeAttribute('data-ok'); else box.dataset.ok=String(ok);
    box.textContent=text;
  };
  function field(id,label,value,integer) {
    const input=attr(el('input'),id);
    input.inputMode=integer?'numeric':'decimal';
    input.value=value; input.maxLength=20; input.autocomplete='off'; input.spellcheck=false;
    const hint=attr(el('span','dev-hint'),id+'Hint');
    input.setAttribute('aria-describedby',hint.id);
    return {box:el('label','cr-field',el('span','',label),input,hint),input,hint,
            value:()=>readNumber(input.value,integer)};
  }
  function options(id,items,choose) {
    const buttons=items.map(([name,caption],i)=>choice('dev'+name,caption,()=>set(i)));
    function set(i) {
      buttons.forEach((b,j)=>b.setAttribute('aria-pressed',String(i===j)));
      choose(i);
    }
    const group=el('div','dev-options',buttons);
    group.setAttribute('role','group');group.setAttribute('aria-label',id);
    set(0);
    return group;
  }
  function predictions() {
    const tasks=[
      ['End','Первый такт паузы после первого импульса',5,true,'К номеру первого активного такта прибавьте ширину. Правый конец интервала исключён.'],
      ['Level','Значение Output на такте 10',0.75,false,'Вычтите задержку 2. Остаток от деления на 8 определяет, попали ли мы в первые три такта периода.'],
      ['Count','Ненулевые отсчёты за такты 0–23',9,true,'Отметьте все начала через каждые 8 тактов от такта 2. Считайте отсчёты внутри интервалов, а не число интервалов.'],
      ['Width','Длительность импульса при 2000 Гц, мс',1.5,false,'Переведите ширину в миллисекунды по формуле 1000 · W / f. При удвоении частоты длительность уменьшается вдвое.']
    ];
    const note=attr(status('Ответьте для Example01. Допустимы точка и запятая.'),'devPredictionNote');
    const fields=tasks.map(([name,text,,integer])=>field('dev'+name,text,'',integer));
    const resetHint=i=>{
      const {hint,input}=fields[i];
      hint.textContent=''; hint.removeAttribute('data-ok'); input.removeAttribute('aria-invalid');
      result(note,null,'Ответ изменён. Повторите проверку.');
    };
    fields.forEach(({input},i)=>input.addEventListener('input',()=>resetHint(i)));
    const check=attr(el('button','primary','Проверить прогноз'),'devCheck');
    check.type='submit';
    const form=el('form','dev-stack',el('div','dev-grid',fields.map(f=>f.box)),row(check,choice('devClear','Очистить',()=>{
      fields.forEach(({input},i)=>{input.value='';resetHint(i);});
      result(note,null,'Прогноз очищен.'); fields[0].input.focus();
    })),note);
    form.addEventListener('submit',e=>{
      e.preventDefault();
      let count=0;
      fields.forEach(({input,hint,value},i)=>{
        const n=value(), ok=n===tasks[i][2];
        if(ok) count++;
        input.setAttribute('aria-invalid',String(!ok));
        result(hint,ok,ok?'Верно.':Number.isNaN(n)?(tasks[i][3]?'Введите целое число от нуля.':'Введите неотрицательное число.'):tasks[i][4]);
      });
      result(note,count===4,count===4?'Все четыре ответа верны. Проверьте два соседних такта 4 и 5 в разделе «Шаги».':'Верно '+count+' из 4. Подсказки приведены у полей.');
    });
    return el('div','cr-layout',
      el('div','cr-main',article(title('01','Самопроверка'),h('Где заканчивается импульс?'),
        p('Рассмотрим первые 24 вызова источника при частоте 1000 Гц. Нумерация тактов начинается с нуля. Каждый отсчёт занимает 1 мс. В последнем вопросе изменим частоту, сохранив параметры.'),
        el('div','dev-params',Object.entries(example).map(([k,v])=>el('span','',labels[k],bold(k+' = '+fmt(v))))),form)),
      el('aside','cr-side',article(h('Правило расчёта'),
        p('S задаёт задержку, W — ширину, P — период в тактах, A — безразмерный уровень. До такта S выход равен нулю. Затем на каждом такте k вычисляем остаток'),
        el('p','dev-equation','r = (k − S) mod P'),
        p('При r < W выдаём A. В остальных случаях выход равен нулю. Первый импульс занимает интервал [S, S + W).'),
        fold('Область значений',p('S — целое число от нуля, W и P — целые числа от единицы, W ≤ P. Амплитуда A лежит в пределах от 0 до 1 включительно.'))),
      article(h('Что измеряем'),
        el('div','dev-link',code('Stimulus.Output'),el('span','','↓'),code('Recorder.InputMatrixData')),
        p('Регистратор получает сигнал источника. Нейрона в схеме нет, поэтому число разрядов по этому ряду определить нельзя.'))));
  }

  const bar=(n,active,second=null)=>{
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.setAttribute('aria-hidden','true'); svg.setAttribute('viewBox','0 0 20 50');
    svg.setAttribute('preserveAspectRatio','none');
    function draw(x,width,value,color) {
      const path=document.createElementNS(svg.namespaceURI,'path');
      path.setAttribute('d','M'+x+' 49h'+width+'v-'+(46*value+2)+'h-'+width+'Z');
      path.setAttribute('fill',color);
      svg.append(path);
    }
    draw(0,second===null?20:9,n,active?'currentColor':'#7b908b');
    if(second!==null) draw(11,9,second,'#a04c14');
    return svg;
  };
  function laboratory() {
    const fields=Object.entries(labels).map(([k,name])=>[k,field('dev'+name,name,fmt(example[k]),k!=='A')]);
    const note=attr(status(''),'devReading');
    const strip=el('div','dev-strip');
    strip.setAttribute('role','group'); strip.setAttribute('aria-label','Отсчёты выхода по тактам');
    const count=el('strong','dev-count');
    let shape=null, next=0;
    const step=attr(button('Шаг','primary',()=>advance(next+1)),'devStep');
    const end=choice('devFinish','До такта 23',()=>advance(ticks));
    const reset=choice('devReset','Применить и сбросить',initialize);
    const cells=Array.from({length:ticks},(_,k)=>{
      const b=button('','dev-cell',()=>read(k));
      strip.append(b);return b;
    });
    function read(k) {
      const {phase,value}=sample(shape,k);
      const reason=phase===null?'идёт задержка':('остаток '+phase+(phase<shape.W?' < W, интервал активен':' ≥ W, пауза'));
      cells.forEach((b,j)=>b.setAttribute('aria-pressed',String(j===k)));
      result(note,null,'Такт '+k+' начинается в '+fmt(k/1000)+' с. '+reason[0].toUpperCase()+reason.slice(1)+'. Output = '+fmt(value)+'.');
    }
    function sync() {
      count.textContent='Вычислено '+next+' из 24';
      step.disabled=end.disabled=!shape || next===ticks;
    }
    function clear() {
      next=0;shape=null;
      cells.forEach((b,k)=>{
        b.disabled=true;b.replaceChildren(el('span','',String(k)));
        b.setAttribute('aria-pressed','false');
        b.setAttribute('aria-label','Такт '+k+' ещё не рассчитан');
      });
      sync();
      result(note,null,'Параметры изменены. Примените их и сбросьте счётчик.');
    }
    function initialize() {
      clear();
      const values=Object.fromEntries(fields.map(([k,f])=>[k,f.value()]));
      const reason=problem(values);
      if(reason) return result(note,false,reason+' Сброс отклонён. Выход равен нулю.');
      shape=values;sync();
      result(note,true,'Сброс выполнен. Output = 0. Следующий вызов соответствует такту 0.');
    }
    function advance(n) {
      if(!shape || n>ticks) return;
      for(;next<n;next++) {
        const {phase,value}=sample(shape,next), b=cells[next];
        b.disabled=false;
        b.prepend(bar(value,phase!==null && phase<shape.W));
        b.setAttribute('aria-label','Такт '+next+', выход '+fmt(value));
      }
      sync();read(next-1);
    }
    const preset=data=>{
      fields.forEach(([k,f])=>{f.input.value=fmt(data[k]);});initialize();
    };
    fields.forEach(([,f])=>f.input.addEventListener('input',clear));
    initialize();
    const response=attr(status('Выберите вывод по результату проверки.'),'devBoundary');
    const answer=(name,caption,ok,text)=>choice(name,caption,()=>result(response,ok,text));
    const edge=field('devMismatch','Первый такт расхождения','',true);
    const feedback=status('Для сравнения используйте Example01.');
    edge.input.addEventListener('input',()=>result(feedback,null,'Проверьте новое значение.'));
    const compare=choice('devCompare','Сверить такт',()=>{
      const k=edge.value();
      if(k===5) result(feedback,true,'Верно. На такте 5 остаток равен 3. Ошибка в условии продлевает импульс на один такт.');
      else result(feedback,false,k===4?'Такт 4 входит в оба интервала. Проверьте следующий такт.':'Отметьте первый остаток, для которого условия r < W и r ≤ W различаются.');
    });
    return el('div','cr-layout',
      el('div','cr-main',article(title('02','Модель в браузере'),h('От сброса к первому отсчёту'),
        p('Сравните проект Example01 с новым экземпляром класса. Параметры меняются только в этой вкладке. Частота равна 1000 Гц.'),
        row(choice('devExample','Example01',()=>preset(example)),choice('devDefaults','Новый компонент',()=>preset(defaults))),
        el('div','dev-vars',fields.map(([,f])=>f.box)),row(reset,step,end),count,strip,note,
        muted('Числа под столбцами обозначают номера тактов. Выберите вычисленный такт, чтобы прочитать уровень и фазу импульса. Выбор сохраняет положение счётчика.')),
      article(h('Найдите ошибку в условии'),
        p('В копии алгоритма для Example01 программист заменил r < W на r ≤ W. На каком такте его результат впервые разойдётся с исходным?'),
        row(edge.box,compare),feedback),
      article(h('Проверка из консоли'),
        p('Для W = 3 и P = 2 команда --check-config завершилась с кодом 0. Допустим ли расчёт?'),
        row(answer('devAllow','Да, файл загружен',false,'Загрузка файла и связи проверены только частично. Проверьте допустимость ширины при Build и Reset.'),
            answer('devReject','Нет, ширина больше периода',true,'Верно. Компонент должен отказаться от инициализации ещё до деления. Проверьте отказ при Build и Reset, затем исправьте параметры.')),response)),
      el('aside','cr-side',article(h('Проверьте границы'),
        el('ol','',
          el('li','','Поставьте W = P. После задержки проверьте соседние периоды. Между импульсами не останется пауз.'),
          el('li','','При A = 0 сравните фазу и измеренный выход. Активный интервал сохранится даже при нулевом сигнале.'),
          el('li','','Задайте W > P, затем P = 0. Оба набора должны быть отклонены перед первым шагом.'),
          el('li','','Верните Example01. На активном такте сбросьте источник. До первого вызова выход снова равен нулю.'))),
      article(h('Порядок проверок'),
        p('В PulseShape.h сначала проверяются параметры. Далее сравнивают k и S. Вычитание из беззнакового счётчика до этой проверки дало бы неверную фазу при k < S.'),
        p('Изменение свойства в NCoursePulse.h требует новой инициализации. После вычисления выхода счётчик увеличивается на единицу.'))));
  }

  function installedBuild() {
    const body=attr(el('div'),'devInstalledSteps');
    let win=true, current=true;
    const system=options('Система с установленным Developer',[['KitWindows','Windows'],['KitLinux','Linux']],i=>{
      win=i===0;
      render();
    });
    const edition=options('Инструкция для Developer',[['Kit21','По описи комплекта'],['Kit20','Архив 0.0.0.20']],i=>{
      current=i===0;
      render();
    });
    function render() {
      const commands=installedCommands(win,current?'manifest':'0.0.0.20');
      const block=key=>el('pre','',code(commands[key]));
      body.replaceChildren(
        p('Откройте '+(win?'PowerShell. В примере уже создана папка C:\\Lab.':'Bash. Для окна потребуется X11 или Xwayland со шрифтами.')+
          ' Замените пути своими. Используйте одну сессию терминала и новую личную папку вне установки. При ошибке остановитесь.'),
        fold('1. Проверить состав установки',
          p(current?'Команды рассчитаны на 0.0.0.21 и 0.0.0.24. Для другой версии сначала сверьте по её документации имена файлов, команды и требования к инструментам. Возьмите из независимой проверенной описи своего комплекта SHA-256 файлов '+(win?'Full/layout.json, NeuroModelerLauncher.exe и CheckDeveloper.cmake.':'Full/Medium/layout.json, NeuroModelerLauncher и DeveloperTools.tar.gz.')+' Введите по запросу ровно 64 шестнадцатеричные цифры. Сначала проверьте сам носитель. Вставляйте каждый блок команд целиком. Если нет описи или проверка не прошла, остановитесь.':
            'Команды ниже рассчитаны на проверенный комплект 0.0.0.20. Для другого выпуска нужны его инструкция и контрольные суммы. Сверьте носитель и SHA-256 файла layout.json с независимой описью своей поставки.'),
          block('check'),
          p('Сверьте version с версией своего комплекта. После успешной проверки найдите developer, designer и console в installed. Убедитесь, что developer равен true. Для следующего шага скопируйте activation без кавычек. После изменения состава повторите проверку.')),
        fold('2. Получить ряд в учебной консоли',
          p('Введите activation при запросе. Скопируйте пример и рассчитайте 0,024 с при частоте 1 000 Гц. Роль developer-console подключает учебный класс.'),
          block('run'),
          p('Сохраните файл Model01/StatisticLog/Stimulus.Output.txt до следующего расчёта. Выберите его на вкладке «Протокол».')),
        fold('3. Проверить результат в Проектировщике',
          p('Откройте вторую копию в роли developer-gui. Найдите связь Stimulus.Output с Recorder.InputMatrixData. Сверьте StartTick, PeriodTicks, WidthTicks и Amplitude с прогнозом.'),
          block('gui'),
          ...(current?[p('Первый блок создаёт Model02 один раз. Для первого и последующих открытий этой копии выполняйте следующий блок.'),block('reopen')]:[]),
          p('В меню Calculate выполните Reset, затем Run N steps с числом шагов 24. Проверьте ряд Model02 в «Протоколе». Сохраните проект и закройте окно. Повторите только команду запуска окна с той же копией. Проверьте свойства, связь и ряд после сброса.')),
        fold('4. Проверить границу импульса на C++17',
          p('В папке Sample01 есть самостоятельный тест. Потребуются CMake и CTest от 3.16 и компилятор C++17. В Windows используйте среду Visual C++ для x64.'),
          ...(!win&&current?[p('Если в Linux нет системного CMake, перейдите к варианту с автономными инструментами ниже. Пропустите команды для build01.')]:[]),
          block('shape'),
          p('В копии Sample01/PulseShape.h замените < static_cast<unsigned>(width) на <= static_cast<unsigned>(width). Из build01 выполните следующий блок целиком. Затем восстановите строгую границу и повторите их.'),
          el('pre','',code(repeatBoundary(win))),
          p('Если сборка завершилась ошибкой, исправьте её. Результат предыдущей программы не проверяет изменённый код.'),
          ...(!win&&current?[
            bold('Вариант с автономными инструментами Linux'),
            p('Выполните первый блок шага 5 один раз. Он проверит комплект и исходную границу в Shape01. После успешного теста вернитесь сюда. В своей копии Sample01/PulseShape.h замените < static_cast<unsigned>(width) на <= static_cast<unsigned>(width).'),
            el('pre','',code(offlineBoundary(false))),
            p('В Shape02 проверьте, что сборка прошла и именно тест границы не прошёл. Восстановите строгую границу < в том же файле.'),
            el('pre','',code(offlineBoundary(true))),
            p('После успешной проверки в Shape03 продолжайте со второго блока шага 5. Повторно распаковывать комплект не требуется.')
          ]:[]),
          p('Ожидаемые коды CTest — 0, 8, 0. Объясните, почему при неверной границе добавляются такты 5, 13 и 21. Установленный класс при этом остаётся прежним.')),
        fold('5. Изменить выход компонента на C++20',
          p(current?(win?'Возьмите версии компилятора и SDK из описания своей поставки. Для 0.0.0.21 и 0.0.0.24 нужны CMake от 3.21, MSVC 14.44.35207 x64, Windows SDK 10.0.26100.0 и английский вывод компоновщика. Поместите отдельный CheckDeveloper.cmake своего комплекта в папку практикума $Lab.':
            'Поместите DeveloperTools.tar.gz своего комплекта в папку практикума $LAB. Нужны пользовательские пространства имён, право на выполнение файлов и чистое окружение загрузчика.'):
            win?'Нужны CMake от 3.21, MSVC 14.52.37025 x64, Windows SDK 10.0.26100.0 и английский вывод компоновщика. Выполните проверку из папки с отдельно полученным и проверенным CheckDeveloper.cmake. Нужен новый каталог Check01.':
            'Нужен отдельный проверенный архив DeveloperTools.tar.gz в папке практикума. В состав Lite и Full он не входит. Потребуются пользовательские пространства имён, право на выполнение файлов и чистое окружение загрузчика.'),
          block('tools'),
          p('После успешной проверки соберите контрольную программу. Для каждого варианта используйте новую папку.'),
          block('control'),
          p('В личной копии NCoursePulse.h замените только Output(0, 0) = output; на Output(0, 0) = 0.5 * output; и оставьте Amplitude равной 0,75. Соберите вторую программу и выполните оба расчёта.'),
          block('half'),
          p('В «Протоколе» проверьте по очереди файл из Control01 и файл из Half01. Объясните, почему при той же длительности импульса выход для Half01 вдвое меньше.')));
    }
    return el('div','cr-layout',
      el('div','cr-main',article(title('03','Работа на компьютере'),h('От прогноза к измерению'),
        p('Для первого расчёта достаточно установленного Developer. Начните с шагов 1–3. Для шагов 4 и 5 понадобятся средства сборки.'),
        system,edition,body)),
      el('aside','cr-side',article(h('Что установить'),
        p('В Lite или Full выберите «Курс» и Developer. Мастер подключит Проектировщик и консоль. Example01 уже входит в Developer. Для шагов 1–3 компилятор и Python не требуются.'),
        p('Для установки «Только NeuroModeler» учебный класс недоступен.')),
      article(h('Две причины отказа'),
        p('На свежей копии замените developer-console на console в проверке --check-config. В обычной консоли нет класса NCoursePulse. Ожидается код 1.'),
        p('В другой копии задайте WidthTicks = 9 при PeriodTicks = 8. Проверьте сообщения при построении и сбросе. Успешная загрузка сама по себе не подтверждает правильность параметров.'))));
  }

  function build() {
    const routes=[installedBuild(),sourceBuild()];
    const route=options('Как вы работаете',[['Installed','Установленный Developer'],['Sources','Полные исходники']],
      i=>routes.forEach((section,j)=>section.hidden=i!==j));
    return el('div','',route,...routes);
  }

  function sourceBuild() {
    const body=el('ol','dev-steps');
    const system=options('Система сборки',[['Windows','Windows'],['Linux','Linux']],i=>{
      const cmd=commands(i===0);
      const block=(...numbers)=>el('pre','',code(numbers.map(j=>cmd[j]).join('\n')));
      body.replaceChildren(
        el('li','',i===0?'Откройте Developer PowerShell для x64 с настроенными MSVC и Qt. Запускайте команды из корня исходного дерева.':'Откройте терминал в корне исходного дерева. Проверьте компилятор C++20 и доступность модулей Qt в среде сборки.'),
        el('li','','Соберите обычную консоль в отдельном каталоге для проверки отсутствующего класса.',block(0,1)),
        el('li','','Включите учебный пример и соберите консоль, приложение и тесты.',block(2,3)),
        el('li','','Проверьте форму сигнала, регистрацию, ошибочные данные и проект. Если появились только два теста C++, проверьте, как CMake нашёл Python.',block(4)),
        el('li','','Запустите полную проверку проекта с обеими консольными программами. Каталог evidence01 должен быть новым.',block(5)),
        el('li','','В evidence01/summary.json сравните три ряда по 24 отсчёта. Первый получен при сохранении проекта, два других — после его открытия в новых процессах консоли и Проектировщика.'));
    });
    return el('div','cr-layout',
      el('div','cr-main',article(title('03','Работа на компьютере'),h('Две сборки из одной редакции'),
        p('Понадобятся исходники NeuroModeler с соответствующими подмодулями и средствами сборки проекта, C++20, Qt с модулем offscreen, CMake, Ninja и Python 3.10 или новее. Используйте отдельную рабочую копию.'),
        p('Проверьте наличие Developer/PulseExample и параметра NMSDK_DEVELOPER_EXAMPLE в корневом CMakeLists.txt. Если их нет, сверьте редакцию и подмодули с SourceVersion.json из Developer. Для этой проверки нужен полный совместимый проект.'),
        system,body)),
      el('aside','cr-side',article(h('Устройство примера'),
        p('В каталоге Developer/PulseExample начните с README.md. Функция sample в PulseShape.h вычисляет один отсчёт. Класс NCoursePulse связывает это правило с четырьмя свойствами и матрицей Output.'),
        fold('Чем отличается NPulseSchedule',p('В существующем NPulseSchedule начало и длительность задаются в секундах. Пересекающиеся импульсы складываются. Для одного периодического сигнала с целыми границами достаточно счётчика тактов. Найдите оба способа задания в исходниках и сравните эффект изменения частоты.')),
        p('В DeveloperLibrary.h найдите CreateClassSamples. Имя класса NCoursePulse используется при загрузке схемы. Stimulus — имя его экземпляра в проекте.'),
        p('В Libraries/Libraries.cpp проверьте подключение библиотеки к обеим программам. После изменения регистрации их нужно пересобрать.')),
      article(h('Что проверить вручную'),
        p('В Проектировщике откройте рабочую копию Example01. Сверьте имена Stimulus и Recorder, классы NCoursePulse и UStatisticDoubleMatrix, а также направление связи от источника к регистратору. На остановленной модели выполните File → Save Config. Перезапустите приложение, снова откройте копию и сверьте четыре свойства и связь.'),
        p('Выберите Calculate → Reset, затем Run N steps и задайте 24 шага. Сохраните StatisticLog/Stimulus.Output.txt до нового сброса. На такте 2 ожидается отметка 0,002 с.'),
        fold('В отладчике',p('Соберите CoursePulseRegistry в отдельном каталоге Debug. Поставьте точки останова в NCoursePulse::initialize и NCoursePulse::ACalculate. Проверьте nextTick для тактов 0, 1, 2, 4 и 5 до записи Output(0,0).')))));
  }

  function signalReport() {
    const file=attr(el('input'),'devSignalFile');
    file.type='file';file.accept='.txt,text/plain';file.hidden=true;
    const pick=attr(button('Выбрать Stimulus.Output.txt','primary',()=>file.click()),'devChooseSignal');
    const note=attr(status('Файл не выбран.'),'devSignalNote');
    pick.setAttribute('aria-describedby',note.id);
    const strip=attr(el('div','dev-strip'),'devSignalStrip');
    strip.setAttribute('role','group');strip.setAttribute('aria-label','Измеренный выход по тактам');
    const detail=attr(status(''),'devSignalTick');
    const second=attr(el('input'),'devSecondFile');
    second.type='file';second.accept=file.accept;second.hidden=true;
    const pair=choice('devChoosePair','Сравнить с записью Half01',()=>second.click());
    pair.setAttribute('aria-describedby','devPairNote');
    const pairNote=attr(status(''),'devPairNote');
    const pairBox=attr(el('div','dev-stack',row(pair),pairNote),'devPair');
    pairBox.hidden=true;
    let revision=0, values=null, half=false, comparison=null;
    function resetPair() {
      revision++;
      second.value='';comparison=null;
      result(pairNote,null,'Откройте второй файл с теми же номерами тактов и временем начала. Слева будет показан исходный ряд, справа — второй.');
    }
    function clear() {
      resetPair();pairBox.hidden=true;
      file.value='';values=null;
      strip.replaceChildren();detail.textContent='';
      result(note,null,'Файл не выбран.');
    }
    function show() {
      if(!values) return;
      const {first,expected,message}=compareSignal(values,half);
      result(note,first<0,(half?'Один ряд, половинный уровень. ':'Исходный класс. ')+message);
      pairBox.hidden=half || first>=0;
      const stats=comparison && comparePair(values,comparison);
      if(stats) result(pairNote,stats.unexpected.length===0,'Сравнение двух записей. '+stats.message);
      const observation=k=>comparison
        ? 'Слева исходный ряд '+fmt(values[k])+', справа второй '+fmt(comparison[k])+'. Ожидалось '+fmt(values[k]/2)+'.'
        : 'Измерено '+fmt(values[k])+', ожидается '+fmt(expected[k])+'.';
      function inspect(k) {
        cells.forEach((b,j)=>b.setAttribute('aria-pressed',String(j===k)));
        detail.textContent='Такт '+k+' начинается в '+fmt(k/1000)+' с. '+observation(k);
      }
      const cells=values.map((v,k)=>{
        const b=button('','dev-cell',()=>inspect(k));
        b.append(bar(v,v>0,comparison?.[k]),el('span','',String(k)));
        b.setAttribute('aria-label','Такт '+k+'. '+observation(k));
        return b;
      });
      strip.replaceChildren(...cells);
      inspect(stats?.first??(first<0?2:first));
    }
    const variant=options('Версия компонента',[['Control','Исходный класс'],['Half','Выход вдвое меньше']],
      i=>{
        if(half!==(i===1) && values) resetPair();
        half=i===1;show();
      });
    async function importSignal(input,feedback,paired) {
      const selected=input.files[0];
      if(paired) {
        if(!values || pairBox.hidden) return;
        resetPair();show();
      } else clear();
      const ticket=revision;
      if(!selected) return;
      if(selected.size>16384) return result(feedback,false,'Файл больше 16 КиБ. Выберите один ряд из 24 тактов.');
      result(feedback,null,'Читаем измерения…');
      try {
        const text=await selected.text();
        if(ticket!==revision) return;
        const signal=readSignal(text);
        if(signal.error) return result(feedback,false,signal.error);
        if(paired) comparison=signal.values;
        else values=signal.values;
        show();
      } catch {
        if(ticket===revision) result(feedback,false,'Не удалось прочитать файл измерений.');
      }
    }
    file.addEventListener('change',()=>importSignal(file,note,false));
    second.addEventListener('change',()=>importSignal(second,pairNote,true));
    return article(title('04','Сопоставление данных'),h('Измерения в установленном Developer'),
      p('Откройте файл из папки StatisticLog рабочей копии Example01. Выберите версию компонента, которую использовали при расчёте.'),
      variant,file,second,row(pick,choice('devClearSignal','Убрать измерения',clear)),note,pairBox,strip,detail,
      fold('Как читать результат',
        p('График показывает выход Stimulus.Output. Выберите такт, чтобы сравнить измерение с прогнозом. Сверяем номера тактов от 0 до 23, время их начала с точностью 10⁻¹² с и каждое значение выхода.'),
        p('Для сравнения двух измерений сначала проверьте исходный класс. Загрузите вторую запись кнопкой «Сравнить с записью Half01». На каждом такте сравниваем выход с половиной исходного значения. При переключении варианта второй ряд убирается.'),
        p('Можно ли получить такую же пару, изменив только Amplitude? Сверьте параметры обеих копий проекта и версии программы. Совпадение рядов с прогнозом само по себе не устанавливает причину изменения.')));
  }

  function protocol() {
    const file=attr(el('input'),'devFile');
    file.type='file';file.accept='.json,application/json';file.hidden=true;
    const pick=attr(button('Выбрать summary.json','primary',()=>file.click()),'devChoose');
    pick.setAttribute('aria-describedby','devValidation');
    const note=attr(status('Файл не выбран.'),'devValidation');
    let revision=0;
    file.addEventListener('change',async()=>{
      const selected=file.files[0], ticket=++revision;
      file.value='';
      if(!selected) return result(note,null,'Файл не выбран.');
      if(selected.size>16384) return result(note,false,'Файл больше 16 КиБ. Выберите только summary.json.');
      result(note,null,'Проверяем данные…');
      try {
        const report=JSON.parse(await selected.text());
        if(ticket!==revision) return;
        const reason=reportProblem(report);
        if(reason) return result(note,false,reason);
        result(note,true,'Пять отпечатков входов и три ряда по 24 отсчёта совпали с Example01. Указаны три разные программы. Обычная консоль сообщила об отсутствии класса, учебная — о недопустимой ширине. Код проверки загрузки '+report.invalid_width.check_config+'. Отказ при Build и Reset проверьте отдельно. Факт исполнения отдельно не проверен.');
      } catch {
        if(ticket===revision) result(note,false,'Не удалось прочитать протокол JSON. Выберите summary.json из каталога проверки.');
      }
    });
    return el('div','cr-layout',
      el('div','cr-main',signalReport(),article(h('Протокол полной сборки'),
        p('Если вы работали с полными исходниками, выберите evidence01/summary.json. Для проверки файла измерений этот протокол не нужен.'),
        file,pick,note,
        choice('devForget','Убрать результат',()=>{revision++; file.value=''; result(note,null,'Файл не выбран.');}),
        fold('Что проверяет страница',
          p('Сверяются SHA-256 пяти файлов проекта, согласованность обозначений учебной консоли, обычной консоли и приложения, сообщения об отсутствии класса и отказе принять некорректную ширину. Для пяти файлов учтены окончания строк LF и CRLF.'),
          p('В каждом ряду выход должен равняться 0,75 на тактах 2–4, 10–12 и 18–20. На остальных тактах ожидается ноль. Проверка останавливается на первом различии.')))),
      el('aside','cr-side',article(h('Граница вывода'),
        p('Каждый файл до 16 КиБ читается в этой вкладке. Данные не отправляются на сервер и не записываются в тетрадь.'),
        p('Согласованность файла с примером не удостоверяет происхождение данных. Протокол можно составить вручную.'),
        p('Для воспроизведения эксперимента сохраните редакцию исходников и подмодулей, версии компилятора и Qt, команды сборки, отчёт CTest, исполняемые файлы и исходные журналы. Укажите первый отличающийся отсчёт и условия сброса.'))));
  }
  const pages=[predictions(),laboratory(),build(),protocol()];
  const nav=options('Этапы практикума',[['Predict','Прогноз'],['Lab','Шаги'],['Build','Сборка'],['Report','Протокол']],
    active=>pages.forEach((section,i)=>section.hidden=i!==active));
  return attr(el('div','',
    el('p','cr-lead','Раздел 10 для разработчика. Сначала предскажем выход NCoursePulse, затем проверим алгоритм по тактам. Сборка и запуск выполняются отдельно на вашем компьютере. Самопроверка в общий результат курса не входит.'),
    nav,...pages,link('← К темам курса','#course','dev-back')),'courseDev');
}
