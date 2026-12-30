"""Check the installed console guide and run its Fig5 example on two private copies."""
import argparse
from hashlib import sha256
from html import unescape
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import urlsplit
from urllib.request import url2pathname


GROUPS = {
    'info': '--help -h -? --help-all --version -v', 'project': '--config -c',
    'validation': '--check-config --validate-config',
    'run': '--start-calc -s --calc-time -t --exit-after-calc -x', 'save': '--save-project -S',
    'descriptions': '--generate-cldesc -g --cldesc-lexicon -l --cldesc-library -C --cldesc-class -K --cldesc-force -F',
    'lab': '--neuron-lab', 'worker': '--portal-run', 'replay': '--portal-replay --portal-replay-ready',
    'capabilities': '--portal-capabilities', 'iris': '--portal-iris2022',
}
INPUTS = ('project.ini','Model_00.xml','Parameters_00.xml','Interface.xml','README.md')
EVENTS = {'PGenerator': [], 'CSNM': [817,2417], 'IaF': [820,2420]}
INDEX = 'console-keys.json'


def check(ok, message):
    if not ok:
        raise ValueError(message)


def unique(items):
    result = {}
    for key,value in items:
        check(key not in result, 'duplicate console key: '+key)
        result[key] = value
    return result


def read(path):
    return path.read_text(encoding='utf-8-sig')


def guide(root, lang, keys):
    text = read(root/lang/'console.html')
    check(f'<html lang="{lang}">' in text and '<script' not in text.lower(), lang+' page')
    chunks = re.split(r'<h2><a name="([a-z0-9-]+)"></a>[^<>]+</h2>',text)
    sections = unique(zip(chunks[1::2],chunks[2::2]))
    check(len(sections)==text.count('<h2>') and 'service' in sections and 'example' in sections, lang+' headings')
    bound = unique((name,'console.html#'+anchor) for anchor,part in sections.items()
                   for name in re.findall(r'<code>(--[A-Za-z0-9-]+|-[a-zA-Z?])</code>',part))
    check(bound==keys,lang+' option anchors')
    for section in GROUPS:
        check((list(sections).index(section)<list(sections).index('service')) ==
              (section in ('info','project','validation','run','save')),lang+' audience '+section)
    links = re.findall(r'<a\s+href="console\.html(?:#([^"]+))?"',read(root/lang/'index.html'))
    check(links and all(not anchor or anchor in sections for anchor in links),lang+' contents link')
    for link in re.findall(r'<a\s+href="([^"]+)"',text):
        check(link[1:] in sections if link.startswith('#') else
              re.fullmatch(r'[a-z0-9-]+\.html',link) and (root/lang/link).is_file(),lang+' bad link '+link)
    check('../styles/help.css' in text and (root/'styles/help.css').is_file(),lang+' stylesheet')

    # Check both shell examples, then execute only the two literal, approved argv vectors.
    # No shell, eval or command copied from HTML runs in this test.
    blocks = [unescape(b) for b in re.findall(r'<pre(?: class="sh")?>(.*?)</pre>',sections['example'],re.S)]
    check(len(blocks)==2,lang+' examples')
    expected = [['--check-config','INI'],['--config','INI','--start-calc','--calc-time','0.4','--exit-after-calc']]
    for block,exe,ini in zip(blocks,(r'.\NeuroModelerConsole.exe','./NeuroModelerConsole'),
                              ('$ini','"$PWD/Fig5/project.ini"')):
        commands = [s.strip().removesuffix(' &&').split() for s in block.splitlines() if 'NeuroModelerConsole' in s]
        check(commands==[[exe]+[ini if t=='INI' else t for t in args] for args in expected],lang+' example commands')
    return expected


def output(job):
    result = {}
    for name,expected in EVENTS.items():
        path = job/'StatisticLog'/(name+'.Output.txt')
        rows = [s.split() for s in read(path).splitlines() if s.strip()]
        check(len(rows)==3200, name+' sample count')
        marks = []
        for tick,fields in enumerate(rows):
            values = [float(v.replace(',','.')) for v in fields]
            check(len(values)==(3 if name=='PGenerator' else 5) and all(map(math.isfinite,values)) and
                  values[0]==tick and abs(values[1]-tick/8000)<1e-12, f'{name} tick {tick}')
            if name!='PGenerator':
                check(values[3] in (0,1),name+' marker')
                if values[3]:
                    marks.append(tick)
        check(marks==expected,name+' spikes')
        result[name]=sha256(path.read_bytes()).hexdigest()
    return result


def exercise(console, project, root, lang, keys):
    example = guide(root,lang,keys)
    with tempfile.TemporaryDirectory(prefix='nm-console-') as tmp:
        base=Path(tmp).resolve()
        app=base/'Guide 01'/'Bin'/'Platform'/'Test'
        app.mkdir(parents=True)
        exe=app/console.name
        shutil.copy2(console,exe)
        job=app/'Fig5'
        job.mkdir()
        for part in INPUTS:
            shutil.copyfile(project/part,job/part)
        help_dir=app.parents[1 if lang=='ru' else 0]/'Help'
        (help_dir/lang).mkdir(parents=True)
        for directory in ('profile','temp','work','appdata','local'):
            (base/directory).mkdir()
        profile=str(base/'profile')
        env=dict(os.environ, HOME=profile, USERPROFILE=profile, APPDATA=str(base/'appdata'),
                 LOCALAPPDATA=str(base/'local'), XDG_CONFIG_HOME=profile, XDG_CACHE_HOME=profile,
                 TEMP=str(base/'temp'), TMP=str(base/'temp'), TMPDIR=str(base/'temp'),
                 QT_QPA_PLATFORM='offscreen', NMSDK_TRAINING_LANGUAGE=lang)
        for variable in ('PATH','LD_LIBRARY_PATH'):
            env[variable]=os.pathsep.join(filter(None,(str(console.parent),env.get(variable))))

        def run(*args, cwd=app):
            p=subprocess.run([str(exe),*args],cwd=cwd,env=env,stdin=subprocess.DEVNULL,timeout=90,
                             stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                             creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            report=p.stdout.decode('utf-8','replace')
            check(p.returncode==0,f'{args[0]} failed ({p.returncode}): '+report[-500:])
            return report

        def link(anchor,*args):
            text=run(*args,cwd=base/'work')
            urls=[urlsplit(s) for s in text.splitlines() if s.startswith('file:')]
            check(len(urls)==1 and not urls[0].netloc and not urls[0].query, lang+' local URL')
            url=urls[0]
            check(Path(url2pathname(url.path))==help_dir/lang/'console.html' and url.fragment==anchor,
                  f'{lang} unexpected help target {url}')
            return text

        check('file:' not in run('--help',cwd=base/'work'),lang+' link to absent page')
        shutil.copyfile(root/lang/'console.html',help_dir/lang/'console.html')
        link('','-h')
        shutil.copyfile(root/INDEX,help_dir/INDEX)
        raw=link('info','--help')
        actual=[key for line in raw.splitlines() if line.lstrip().startswith('-')
                for key in re.findall(r'(?<!\S)(?:--[\w-]+|-[a-zA-Z?])(?=[,\s]|$)',line)]
        allowed=set(keys)
        if os.name!='nt' and '-?' not in actual:
            allowed.remove('-?')
        check(set(actual)==allowed and len(actual)==len(allowed), 'different --help flags '+str(set(actual)^allowed))
        link('info','--help-all')
        link('run','--help','--calc-time','0.4')
        link('validation','--help','--validate-config',str(job/'project.ini'))
        check(not (job/'StatisticLog').exists(),lang+' help started a calculation')
        def argv(line):
            return [str(job/'project.ini') if t=='INI' else t for t in line]
        for name in ('--check-config','--validate-config'):
            report=run(name,*argv(example[0])[1:])
            check('Configuration is VALID' in report and 'Warnings: 0' in report,lang+' validation')
        check(not (job/'StatisticLog').exists(),lang+' validation ran the model')
        run(*argv(example[1]))
        check(all((project/n).read_bytes()==(job/n).read_bytes() for n in INPUTS),lang+' changed input')
        return dict(options=len(actual),files=output(job),events=EVENTS,ticks=3200)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('console','project','help-root'):
        parser.add_argument('--'+name,required=True,type=Path)
    args=parser.parse_args()
    root=args.help_root.resolve(strict=True)
    keys=json.loads(read(root/INDEX),object_pairs_hook=unique)
    expected=unique((k,'console.html#'+a) for a,names in GROUPS.items() for k in names.split())
    check(len(keys)==34 and keys==expected,'console-keys.json drift')
    results={lang:exercise(args.console.resolve(strict=True),args.project.resolve(strict=True),root,lang,keys)
             for lang in ('ru','en')}
    check(results['ru']==results['en'],'different results between guides')
    print(json.dumps(dict(keys=len(keys), **results),ensure_ascii=True))


if __name__=='__main__':
    main()
