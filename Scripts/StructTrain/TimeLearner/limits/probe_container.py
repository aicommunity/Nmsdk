"""Rebuild just the UContainer translation unit and run a minimal Rdk constructor check."""
import argparse
import json
import shlex
import subprocess
from pathlib import Path

MAIN = """
#include "UContainer.h"
#include "UEngine.h"
#include "UEnvironment.h"
namespace RDK {
// The standalone probe must not initialize the application or any predefined network.
bool RdkCreatePredefinedStructure(UEnvironment*, int) { std::abort(); }
bool RdkLoadPredefinedLibraries(std::list<ULibrary*>&) { std::abort(); }
bool RdkLoadPredefinedCrPropFunctions(UStorage*) { std::abort(); }
}
struct Probe : public RDK::UContainer {
    Probe* New() override { return new Probe; }
    bool ADefault() override { return true; }
    bool ABuild() override { return true; }
    bool AReset() override { return true; }
    bool ACalculate() override { return true; }
};
int main() {
    Probe p;
    if (p.GetCalculationDurationThreshold()!=-1 || p.GetMaxCalculationDuration()!=-1) return 1;
    return 0;
}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('build', type=Path)
    parser.add_argument('dest', type=Path)
    parser.add_argument('--opt', choices=['0','1','2','3'], default='1')
    parser.add_argument('--engine', type=Path)
    a = parser.parse_args()
    base, work = a.build.resolve(), a.dest.resolve()
    work.mkdir()
    unit, = [x for x in json.loads((base/'compile_commands.json').read_bytes())
             if x['file'].endswith('/UContainer.cpp')]
    src = Path(unit['file'])
    flags = shlex.split(unit['command'])
    flags = flags[:flags.index('-o')]
    flags += ['-O'+a.opt, '-g1', '-fsanitize=undefined', '-fno-sanitize-recover=all',
              '-fno-omit-frame-pointer', '-I'+str(src.parent)]
    if a.engine:
        src = a.engine.resolve()/'UContainer.cpp'
        flags.insert(1, '-I'+str(src.parent))
    (work/'probe.cpp').write_text(MAIN)
    test = base/'Tests/Integration/Libraries'
    link = shlex.split((test/'CMakeFiles/Test_IntervalScale.dir/link.txt').read_text())
    libs = link[link.index('-o')+2:]
    for name, file in [('probe',work/'probe.cpp'), ('container',src)]:
        subprocess.run(flags+['-c', str(file), '-o', str(work/(name+'.o'))],
                       cwd=unit['directory'], check=True)
    subprocess.run([flags[0], '-fsanitize=undefined', str(work/'probe.o'),
                    str(work/'container.o'), '-o', str(work/'probe'), *libs],
                   cwd=test, check=True)
    subprocess.run([str(work/'probe')], cwd=work, check=True)
    print('PASS', a.opt)


if __name__ == '__main__':
    main()
