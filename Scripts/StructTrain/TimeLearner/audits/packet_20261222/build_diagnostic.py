"""Диагностическая консоль: произвольные последовательности импульсов и проводимости контактов.

build_diagnostic.py <каталог сборки аудита> <рабочий каталог> <имя программы>
Меняется только копия PacketController.cpp вне репозитория (приём из build_c17r_history.py).
Обучение в этой программе запрещено; модели принимаются только готовые.
"""
from pathlib import Path
import json, shlex, shutil, subprocess, sys


def instrument(s):
    def edit(old, new):
        nonlocal s
        if s.count(old) != 1:
            raise ValueError(f'{s.count(old)} x {old}')
        s = s.replace(old, new)
    # Входы: любые строки из 1–256 возрастающих тактов.
    edit('    std::vector<Ticks> panel;\n', '    std::vector<Ticks> panel;\n    std::vector<std::vector<int>> wide;std::vector<int> now;\n')
    edit('panel=inputs.empty()?std::vector<Ticks>{}:PanelRows(inputs,diagnostic ? &center : nullptr);',
         '''wide.clear();
        if(!inputs.empty())for(const auto& row:QJsonDocument::fromJson(QByteArray::fromStdString(inputs)).array()) {
            std::vector<int> v;for(const auto& k:row.toArray())v.push_back(int(Count(k,1,ShortPacket::Samples-40)));
            Require(!v.empty() && v.size()<=256 && std::is_sorted(v.begin(),v.end()),"audit_input");
            wide.push_back(v);
        }
        (void)center;panel.assign(wide.size(),Ticks{20,60,100,520});''')
    edit('''        matrix.Assign(4,1,0.);
        for(int i=0;i<4;++i)
            matrix(i,0)=ticks[i]<0 ? -1. : (ticks[i]-(i?ticks[i-1]:0))/20000.;''',
         '''        (void)ticks;now=wide.at(index);
        if(int(dataset->MaxSpikesPerFeature)!=int(now.size()))dataset->MaxSpikesPerFeature=int(now.size());
        matrix.Assign(int(now.size()),1,0.);
        for(int i=0;i<int(now.size());++i)matrix(i,0)=(now[i]-(i?now[i-1]:0))/20000.;''')
    edit('data.GetRows()==4 && data.GetCols()==1', 'data.GetRows()==int(now.size()) && data.GetCols()==1')
    edit('for(int i=0;i<4;++i)*samples << data(i,0);', 'for(int i=0;i<4;++i)*samples << (i<data.GetRows()?data(i,0):-1.);')
    edit('Require(onsets<4 && pattern[onsets]==tick,"packet_stimulus_tick");', 'Require(onsets<int(now.size()) && now[onsets]==tick,"packet_stimulus_tick");')
    edit('Require(onsets==(pattern[3]<0 ? 3 : 4),"packet_stimulus_count");', 'Require(onsets==int(now.size()),"packet_stimulus_count");')
    edit('if(start){\n                s.panel={ticks};', 'Require(!start,"audit_recognition_only");\n            if(start){\n                s.panel={ticks};')
    # Проводимости двух дальних контактов задаются отдельно.
    edit('const double tipResistance=shared?proposal["shared_resistance"].toDouble():86e6;',
         '''const double tipResistance=shared?proposal["shared_resistance"].toDouble():proposal["tip_resistance"].toDouble(86e6);
    const double distalResistance=shared?tipResistance:proposal["distal_resistance"].toDouble(86e6);''')
    edit('''    if(shared) {
        for(int i=0;i<2;++i) {
            auto& bounds=config.search.bounds.at(i);
            config.model.inputs.at(i).resistance=tipResistance;
            bounds.minimumResistance=bounds.maximumResistance=tipResistance;''',
         '''    {
        for(int i=0;i<2;++i) {
            auto& bounds=config.search.bounds.at(i);
            const double value=i?distalResistance:tipResistance;
            config.model.inputs.at(i).resistance=value;
            bounds.minimumResistance=bounds.maximumResistance=value;''')
    edit('{distal,1,shared ? tipResistance : 86e6}', '{distal,1,distalResistance}')
    return s


def build(base, work, exe):
    work.mkdir(); target = base/'build'
    unit, = [x for x in json.loads((target/'compile_commands.json').read_bytes()) if x['file'].endswith('/PacketController.cpp')]
    src = Path(unit['file']); copy = work/src.name; copy.write_text(instrument(src.read_text())); obj = work/(src.name+'.o')
    cmd = shlex.split(unit['command']); cmd[cmd.index(str(src))] = str(copy); cmd[cmd.index('-o')+1] = str(obj)
    subprocess.run(cmd+['-I', str(src.parent)], cwd=unit['directory'], check=True)
    lib = work/'libNmsdk-PulseLib.core.a'; shutil.copyfile(next(target.rglob(lib.name)), lib)
    subprocess.run(['ar', 'rs', lib, obj], check=True)
    cwd = target/'App/NeuroModelerConsole'; cmd = shlex.split((cwd/'CMakeFiles/NeuroModelerConsole.dir/link.txt').read_text())
    i, = [k for k, x in enumerate(cmd) if x.endswith('/'+lib.name)]; cmd[i] = str(lib)
    dest = base/'runtime/Release'/exe
    if dest.exists():
        raise FileExistsError(dest)
    cmd[cmd.index('-o')+1] = str(dest); subprocess.run(cmd, cwd=cwd, check=True); print(dest)


if __name__ == '__main__':
    build(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve(), sys.argv[3])
