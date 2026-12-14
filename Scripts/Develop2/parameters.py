"""Inspect the persisted model and the separate overlay, ignoring XML spelling and property order."""
import sys
from pathlib import Path
from validate import rows, sdk, write
from native import read

def collect(folder, file):
    parameters = {}
    def key(node):
        path = []
        while node is not None and node.tag != 'Model':
            if node.tag not in ('Components','Parameters'):
                path.append(node.tag)
            node = node.getparent()
        return '.'.join(reversed(path))

    def value(text):
        try:
            return tuple(float(x) if any(c in x for c in '.eE') else int(x) for x in text.replace(',', '.').split())
        except ValueError:
            return text

    tree = read(folder/file).find('Model')
    for section in tree.iter('Parameters'):
        for field in section.iterdescendants():
            if len(field) or not field.text or not field.text.strip():
                continue
            path = key(field)
            parameters.setdefault(path,[]).append(value(field.text))
    return parameters

def main(work):
    assert work.is_relative_to(sdk/'.lab') and __debug__
    data = rows(work/'Projects-Validation.csv')
    records = []
    changes = []
    for path in sorted({r['project'] for r in data}):
        name = Path(path).name
        for file in ('Model_00.xml','Parameters_00.xml'):
            for stage in range(4):
                current = collect(work/'samples'/name/str(stage)/'project',file)
                if stage:
                    changed = []
                    for key in sorted(current.keys() | previous.keys()):
                        left, right = previous.get(key), current.get(key)
                        if left != right:
                            changed.append(key)
                            changes.append([name,file,stage,key,str(left),str(right)])
                    records.append([name,file,stage,len(previous),len(current),len(changed)])
                previous = current
    write(work/'Parameters.csv','project file cycle before after differences',records)
    write(work/'Parameter-Changes.csv','project file cycle path before after',changes)
    print(len(records),len(changes))
    assert len(records)==174
    for project, file, cycle, path, before, after in changes:
        assert cycle == 1
        if before == 'None':
            continue
        if after == 'None':
            assert path == 'Recorder.MemoryMonitor' and before == '[(0,)]'
        else:
            assert project == 'N03Capacity' and path == 'PGenerator.Frequency'
            assert before == '[(3.3333333333333335,)]' and after == '[(0,)]'
            # The transit generator resets the instantaneous frequency until
            # the first pattern. The configured frequency must remain intact.
            for stage in range(4):
                params = collect(work/'samples'/project/str(stage)/'project',file)
                assert params['PGenerator.PatternFrequency'] == [(10/3,)]
                assert params['PGenerator.UsePatternOutput'] == [(1,)]

if __name__ == '__main__':
    main(Path(sys.argv[1]).resolve())
