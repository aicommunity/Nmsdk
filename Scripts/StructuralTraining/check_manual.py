"""Verify the shipped guide against named controls, dynamic actions and anchors."""
from pathlib import Path
import argparse
import csv
import re
from html.parser import HTMLParser

root = Path(__file__).resolve().parents[2]
src = root / 'Libraries/Nmsdk-PulseLib/GUI/Qt/StructuralTraining'
help_dir = root / 'Bin/Help'
groups = {
    'training#catalog': 'trainingHome trainingRecent trainingHomeAction',
    'training#create': 'newExperiment new wizard* trainingClassCount trainingDataSource trainingSamplesPerClass spikePrototypeHint',
    'training#files': 'menuAbout workspaceView structuralMain trainingTools openProjectAction saveTraining exitTraining openArchiveAction toDesigner trainingPanes trainingBody trainingResearchFolder',
    'training-controls#keys': 'train repeat pause step stop verify undoRebuild report trainingCommands trainingKeys',
    'training-controls#navigation': 'structuralTraining trainingHelp allGuides trainingContext datasetTab trainingTabs trainingSection structureViews recognitionViews archiveViews',
    'training-controls#more': 'more resetModel readModel openExperiment',
    'training-controls#status': 'experimentTitle trainingStatus',
    'training-data#spikes': 'detachPattern applyDelay delayUnit inputDelays individualRaster spikeEditor spikeInput spikePatternEditor spikeRow spikeDelay editPattern',
    'training-data#rows': 'inputCountChanged addPattern datasetMenu datasetStatus patternDataset patternRole patternSplit patterns',
    'training-data#ticks': 'featureSplitPreview importPreview',
    'training-data#encoding': 'featureRanges featureEncoding',
    'training-protocols': 'protocol',
    'training-parameters': 'neuronParameters',
    'training-parameters#RefinedSynapseLock': 'RefinedSynapseLock',
    'training-parameters#UseDiscreteStart': 'UseDiscreteStart discreteStartHint',
    'training-parameters#network': 'NeuronTrainerClassName UseLateralInhibition',
    'training-parameters#trainer': 'AmplitudeNormalizationMode',
    'training-parameters#initialStructure': 'manualStructure',
    'training-parameters#SynapseResistanceStep': 'equalSynapses',
    'training-plots#scale': 'overlayFirst axisRange signalLegend peaks',
    'training-plots#errors': 'convergence convergenceAmplitude progressMetric',
    'training-plots': 'inputSelector signalKind tracePrototype waveform',
    'training-history#steps': 'historicalBanner unlockExploration allComparisonColumns stepStage stepAnswer studyTabs epochTrace irisProfiles irisStudy openIrisProfile studyComparison freshStudy',
    'training-history#control': 'referencePanel consoleStudy',
    'training-results#iterations': 'trainingHistory',
    'training-results#archive': 'exportRuns restoreRun experiments experimentsMenu fullTraces runMetrics runsComparison runsComparisonRows enlargeRunsComparison',
    'training-results#structure': 'inputStructure neuronStructure prototypeTree trainPrototype',
    'training-results#recognition': 'confusion decisionRule recognitionRows testSummary',
    'training-results#threshold': 'applyThreshold calibrate criterion maxFpr networkSweep sweepAxis sweepFactors testSplit thresholdSweep thresholdInfo',
}
mapping = {key: topic for topic, ids in groups.items() for key in ids.split()}
for name in 'quickIris quickMC openProject openArchive currentProject research'.split():
    mapping[name] = 'training#catalog'
for name in 'Learner MC03Learner SpikeLearner'.split():
    mapping['wizard'+name] = mapping['create'+name] = 'training#create'
for name in 'Learner MC03Learner Trainer MC03Trainer SpikeLearner SpikeTrainer'.split():
    mapping['new'+name] = 'training#create'
for field in ('backend','dataSource','inputs','threshold','rate'):
    mapping['wizard/'+field] = 'training#create'
for label in ('Назначить основной','Назначить отвлекающий','Выше','Ниже','Обучение','Калибровка','Тест'):
    mapping['Данные / '+label] = 'training-data#rows'
texts = {f.stem: f.read_text(encoding='utf-8-sig') for f in src.glob('*.cpp')}
source = '\n'.join(texts.values())
for name in re.findall(r'field\(form,"(\w+)"', source) + ['initialStructure', 'HistoricalCompatibility']:
    mapping[name] = 'training-parameters#' + name
for name in re.findall(r'action\(trText\("([^"]+)"', texts['PatternDatasetWidget']):
    mapping['Данные / ' + name] = ('training-data#encoding' if any(s in name for s in ('признак','Сохранить','Разбить','Открыть')) else 'training-data#rows')
for name in re.findall(r'shortcut\(\w+,"([^"]+)"', source):
    mapping[name] = 'training-controls#keys'
for name in ['Ctrl+O','Ctrl+S','Alt+Home','Ctrl+Shift+O','F1','F2','Ctrl+F']:
    mapping[name] = 'training-controls#navigation'
for name in 'single independent preset compare second incremental network native frozen pca'.split():
    mapping['protocol/' + name] = 'training-protocols#' + name
for i in range(9):
    mapping['signalKind/' + str(i)] = 'training-plots#signal' + str(i)
for i in range(7):
    mapping['progressMetric/' + str(i)] = 'training-plots#errors'
for key in ('axisRange','delayUnit'):
    for i in range(3):
        mapping[f'{key}/{i}'] = mapping[key]
rx = r'\b(?:setObjectName|tool|choice|button|grid|action|field|table|TrainingPlot|spin|command|checkBox|edit|addAction)\(\s*(?:\w+,\s*)?"([\w.]+)"'
names = set(re.findall(rx, source))
names.update(re.findall(r'(?:command|add)\([^\n]*?,"(\w+)",\[',source))
names.update(re.findall(r'add\(file,\w+,"(\w+)"',source))
missing = sorted(names - mapping.keys())
if missing:
    raise SystemExit('Missing control topics: '+str(missing))

class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.anchors, self.links, self.images = set(), [], []
        self.feed(path.read_text(encoding='utf-8-sig'))

    def handle_starttag(self, tag, attrs):
        d = dict(attrs)
        if tag == 'a' and 'name' in d:
            assert d['name'] not in self.anchors, d
            self.anchors.add(d['name'])
        if 'href' in d:
            self.links.append(d['href'])
        if tag == 'img':
            self.images.append(d['src'])

def verify(lang):
    folder = help_dir / lang
    pages = {f.name: Page(f) for f in folder.glob('*.html')}
    assert 'training.html' in Page(folder/'index.html').links
    for name, page in pages.items():
        for link in page.links:
            target, _, anchor = link.partition('#')
            if target.startswith(('https:', 'http:', 'mailto:')) or target in page.images:
                continue
            if target == '../styles/help.css':
                assert (folder/target).is_file()
                continue
            other = pages[target or name]
            assert not anchor or anchor in other.anchors, (lang, name, link)
        for img in page.images:
            assert (folder/img).read_bytes().startswith(b'\x89PNG\r\n\x1a\n'), img
    for topic in set(mapping.values()) | set(re.findall(r'"(training[\w-]*)\.html(#[\w]+)?"',source)):
        path, _, anchor = (''.join(topic) if isinstance(topic, tuple) else topic).partition('#')
        page = pages[path+'.html']
        assert not anchor or anchor in page.anchors, (lang, topic)
    print(lang, len(pages), 'pages', sum(len(p.anchors) for p in pages.values()), 'anchors',
          sum(len(p.images) for p in pages.values()), 'illustrations')
    return {f: p.anchors for f,p in pages.items()}

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--csv', type=Path)
    options = parser.parse_args()
    if verify('ru') != verify('en'):
        raise SystemExit('The two guides use different anchors')
    print(len(names),'named controls,',len(mapping),'coverage entries')
    if options.csv:
        options.csv.parent.mkdir(parents=True,exist_ok=True)
        with options.csv.open('w', encoding='utf-8-sig', newline='') as stream:
            out = csv.writer(stream, lineterminator='\n')
            out.writerow(['Control or action','Guide topic (ru/en)'])
            for item, topic in sorted(mapping.items()):
                name, _, anchor = topic.partition('#')
                out.writerow([item, name + '.html' + ('#' + anchor if anchor else '')])
