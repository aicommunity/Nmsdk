"""Run ordinary console calculations on disposable copies of the six examples."""
import csv, subprocess, shutil, sys, re
from pathlib import Path
import xml.etree.ElementTree as ET

exe, configs, output = (Path(f).resolve() for f in sys.argv[1:])
output.mkdir(parents=True, exist_ok=False)
expected = {'trainer': ('17 7 20 20 1', '28 14 31 31 1'),
            'learner': ('18 7 20 20 1', '29 15 31 31 1')}
base = configs/'SpikeSamples/StructTrain'
projects = [base/'Prepared'/k for k in expected] + [
    base/'SpikeTrainer', base/'SpikeAnsTrainer',
    configs/'!OldConfigs/Test_3classes_4ex',
    configs/'SpikeSamples/Classifier/SpikeIrisClassifier']
with (output/'results.csv').open('w', newline='', encoding='utf-8') as stream:
    writer = csv.writer(stream)
    writer.writerow(['project','run','cycle','seconds','lengths','synapses'])
    for project in projects:
        name = project.name
        training = name in expected
        for run in range(3 if training else 1):
            src = project
            for cycle in range(4 if run == 0 else 1):
                dest = output/name/str(run)/str(cycle)
                shutil.copytree(src, dest, ignore=shutil.ignore_patterns('EventsLog','History.xml'))
                ini = dest/'project.ini'
                text = ini.read_bytes()
                if training or 'Iris' in name or name.startswith('Test_'):
                    assert b'README.md' in text and (dest/'README.md').stat().st_size
                seconds = 36 if training and not cycle else (0.7 if training else 0.02)
                model = dest/'Model_00.xml'
                before = model.stat().st_mtime_ns
                with (dest/'console.log').open('wb') as log:
                    subprocess.run([exe,'-c',ini,'-s','-t',str(seconds),'-x','-S'],
                                   cwd=exe.parent, stdout=log, stderr=subprocess.STDOUT, check=True)
                assert model.stat().st_mtime_ns != before
                tree = ET.parse(model)
                ET.parse(dest/'Parameters_00.xml')
                lengths = synapses = ''
                if training:
                    lengths = tree.findtext('.//NumDendriteMembranePartsVec')
                    parts = [n for n in tree.iter() if re.fullmatch(r'Dendrite\d+_\d+', n.tag)]
                    counts = [sum(n.tag.startswith(f'Dendrite{i}_') for n in parts) for i in range(1,6)]
                    assert counts == list(map(int,lengths.split())), counts
                    synapses = ' '.join(str(max(sum(c.tag.startswith('ExcSynapse') for c in n.findall('Components/*'))
                                            for n in parts if n.tag.startswith(f'Dendrite{i}_'))) for i in range(1,6))
                    assert tree.findtext('.//IsNeedToTrain')=='0'
                    assert abs(float(tree.findtext('.//LTZThreshold'))-.0115)<1e-12
                    assert (lengths,synapses)==expected[name], (lengths,synapses)
                writer.writerow([name,run,cycle,seconds,lengths,synapses])
                stream.flush()
                src = dest
