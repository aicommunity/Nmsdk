"""Build-time split of the canonical Portal.qrc resources. No runtime Python.

A part belongs to the package that enables the enclosed feature. For example
the course panel in network.js travels in course, and is reached only from
control. Nested parts are AND conditions. Static archives are separate from
the reader UIs and remain usable for course illustrations and run comparison.
"""

_GROUPS = {
    "portal": ("index.html", "portal.js", "portal.css", "plot.js", "guide.js",
               "guide.css", "guide.json", "components.js", "components.css",
               "components/ComponentGuide.json", "components/properties.json"),
    "course": ("course.js", "course-model.js", "course-proof.js", "course-developer.js",
               "course.css", "course.json", "course-starter.json"),
    "publications": ("research.js", "research.css", "ScienceCatalog.json",
                     "ScienceDecisions.json", "iris.js", "iris.css"),
    "control": ("dispatch.js", "network.js", "network.css"),
}


class _Source:
    """Fail the build on a missing or ambiguous anchor, never guess a line number."""

    def __init__(self, path, data, groups):
        self.path = path
        self.text = data.decode("utf-8").replace("\r\n", "\n")
        self.groups = groups

    def _index(self, marker):
        if self.text.count(marker) != 1:
            raise ValueError(f"{self.path}: expected exactly one {marker!r}")
        return self.text.index(marker)

    def replace(self, marker, replacement):
        self._index(marker)
        self.text = self.text.replace(marker, replacement)

    def span(self, first, stop):
        i = self._index(first)
        j = self._index(stop)
        if i >= j:
            raise ValueError(f"{self.path}: {first!r} must precede {stop!r}")
        return self.text[i:j]

    def part(self, group, name, first, stop=None):
        """Move one literal or a half-open range into a uniquely addressed part."""
        value = first if stop is None else self.span(first, stop)
        key = name + ".part"
        if key in self.groups[group]:
            raise ValueError(f"duplicate part {group}/{key}")
        self.replace(value, f"@@NM({group}/{key})@@")
        self.groups[group][key] = value.encode("utf-8")


def _html(s):
    s.replace("<title>Восстановление потенциала · NeuroModeler</title>", "<title>NeuroModeler</title>")
    s.replace('class="brand" href="#fig5" aria-label="NeuroModeler, разбор Fig5"',
              'class="brand" href="#help" aria-label="NeuroModeler"')
    for group, menu in (
        ("course", '<a href="#course">Курс</a>'),
        ("publications", '<a href="#fig5">Публикации</a>'),
        ("control", '<a href="#control">Управление</a>\n'),
    ):
        s.part(group, "menu", menu)

    # Results for the two archive readers must also be visible and erasable
    # without a course. Keep a single copy and move it back when both exist.
    results = s.span('    <article class="panel"><h2>Мои результаты по архивам</h2>',
                     '    <article class="panel" id="signalPractice">')
    s.replace(results, "")
    end = '  </section>\n  <section id="fig5-signals"'
    s.replace(end, '    <div id="archiveResults" class="prose">\n' + results + '    </div>\n' + end)
    s.replace("Удалить их можно в разделе «Курс».",
              "Удалить их можно в блоке «Мои результаты по архивам».")
    s.part("course", "practice", "<dt>Запуск в штатной программе</dt>", "</dl>\n      <p id=\"storeNote\">")
    s.part("course", "go", '<a href="#course" id="goCourse">', '\n    </div>\n    <section class="panel interpretation"')
    for name in ("signalsCourse", "irisCourse"):
        s.part("course", name.lower(), f'<a href="#course" id="{name}">Мои результаты →</a>')
    s.part("control", "iris", '        <section id="irisLive"', '      </details>\n    </div>\n    <div class="under">')
    s.part("publications", "readers", '  <div id="papers"', '  <section id="course"')
    s.part("publications", "dialogs", '<dialog id="source"', '</body>')
    s.part("publications", "guide", '    <div id="guideFig5"', '    <dialog id="guideFigure"')
    s.part("publications", "lessons", '    <h2>Работа с архивами</h2>', '    <article class="panel" id="signalPractice">')
    s.part("control", "experiment", '    <article class="panel" id="signalPractice">',
           '    </div>\n  </section>\n  <section id="components"')
    s.part("course", "page", '  <section id="course"', '  <section id="components"')
    s.part("course", "server", '          <details id="courseServer"', '        </section>\n      </section>\n      <aside class="panel" aria-labelledby="serverProjectTitle">')
    s.part("publications", "back", '<a href="#fig5">Вернуться к архиву →</a>')
    s.part("publications", "exercise", '      <div class="under">\n        <p>Запуски и просмотр результатов',
           '    </div>\n  </section>\n  <section id="servers"')
    s.part("control", "page", '  <section id="control"', '</main>')


def _portal(s):
    # The router resolves only real sections. Keep location.hash aligned
    # because the lazy modules check it again after their asynchronous load.
    s.replace("let data, draw, peaks;", "let draw, peaks;")
    s.replace("let guide;", """let data, guide;
const home=['fig5','course','control'].find(id=>$(id)) || 'help';
document.querySelector('.brand').href='#'+home;
document.querySelector('.skip').onclick=event=>{
  event.preventDefault();
  $('main').focus();
};""")
    s.replace("  const requested=location.hash.slice(1);", "  let requested=location.hash.slice(1);")
    s.replace(s.span("  const name=hash==='components'", "  document.querySelectorAll('.page')"),
              """  const route=hash.startsWith('components?')?'components':
    /^(components|research|help)\\//.test(hash)?hash.split('/')[0]:hash;
  let name=route;
  if(!$(route)?.classList.contains('page')){
    name=hash=requested=home;
    history.replaceState(history.state,'','#'+home);
  }
""")
    s.replace("  const hash=requested.startsWith", "  let hash=requested.startsWith")
    s.replace("  $('papers').hidden=!paper;", "  if($('papers')) $('papers').hidden=!paper;")
    s.replace("document.querySelectorAll('nav a')", "document.querySelectorAll('header nav a')")
    s.part("publications", "state", "const buttons =", "function warn(text)")
    s.part("publications", "fig", "function restore()", "let irisModule, serverModule, archivePractice;")
    s.part("publications", "openiris", "function loadIris()", "function openServers()")
    s.part("control", "servers", "function openServers()", "function restoreIrisSkills()")
    s.part("publications", "skills", "function restoreIrisSkills()", "let data, guide;")
    s.part("publications", "show", "  if(name==='fig5'&&draw)", "  if(name==='servers')")
    s.part("control", "show", "  if(name==='servers')", "  if(name==='course')")
    s.part("publications", "restore", "    restoreIrisSkills();")
    s.replace("    $('courseArchive').hidden=requested!=='course';",
              "    $('courseArchive').hidden=requested!=='course' || !$('courseArchive').childElementCount;")
    s.part("course", "show", "  if(name==='course')", "  if(name==='components')")
    s.part("publications", "signals", "// A sample reports", "window.addEventListener('hashchange'")
    s.replace("restore();skills();page();", """if($('courseArchive')) $('courseArchive').insertBefore($('archiveResults'),$('signalPractice'));
else restoreIrisSkills();
restore();skills();
page();""")
    s.part("control", "workspace", "const dispatchEnabled=", "if($('courseArchive'))")
    s.part("publications", "setup", "if($('courseArchive'))", "page();")
    s.part("control", "address", "$('address').textContent=location.host;")
    s.part("publications", "buttons", "const controls=[", "async function openArchive()")
    s.part("control", "ready", "    $('archiveState').textContent='Fig5 · 3 200 тактов';")
    s.part("control", "unread", "    $('archiveState').textContent='Запись не прочитана';")
    s.part("publications", "plot", "    peaks=maxima(data);", "@@NM(control/ready.part)@@")
    s.part("publications", "samples", "    controls.forEach(b=>{b.disabled=false;});",
           "  } catch {\n    $('signalLoading').textContent='Запись Fig5 недоступна.';")
    s.part("publications", "nosignals", "    $('signalLoading').textContent='Запись Fig5 недоступна.';")
    s.part("publications", "noplot", "    $('loading').hidden=false;", "    warn('Не удалось открыть запись Fig5.")
    s.part("control", "dispatch", s.text[s._index("if(dispatchEnabled) {\n  import('./dispatch.js')"):])


def _guide(s):
    s.part("publications", "guidekey", "const archive='fig5-archive'", "let loading, index, searchHash, current;")
    s.part("publications", "guidelink", "    if(group.pages.includes('portal-runs'))", "    item.append(heading,list);")
    s.part("publications", "guideindex", "  rows.push({page:'Публикации'", "  return rows.map(row=>")
    s.part("publications", "guideshow", "  if(name===archive", "  if(!extra.length&&Object.hasOwn(book.pages,name)")
    s.part("publications", "guidesection", "'Fig5',")


def _iris(s):
    s.part("control", "series", "const states={", "async function initialize()")
    s.part("control", "startseries", "    if(document.documentElement.dataset.dispatch==='on') control(stages);")


def _course(s):
    s.replace("const links=topic.links.map(", "const links=topic.links.filter(x=>!x.section || $(x.section)).map(")
    s.replace("link('Выбрать точный отсчёт →','#fig5-signals')",
              "$('fig5-signals') ? link('Выбрать точный отсчёт →','#fig5-signals') : null")
    s.replace("if(reading && !record.length) entry.append", """if(reading && !record.length && !$('papers'))
      entry.append(muted('Для проверки по архиву нужен раздел «Публикации».'));
    if(reading && !record.length && $('papers')) entry.append""")
    s.part("control", "desktop", "    if(item.skill==='desktop'", "    if(record.length) {")
    s.replace("&& document.documentElement.dataset.dispatch!=='on')",
              "&& (!$('control') || document.documentElement.dataset.dispatch!=='on'))")


def _dispatch(s):
    # Remove the imports as well as the observers. Starting a calculation
    # must neither require nor read a personal course record.
    s.part("course", "proof", "import {createCourseProofs}", "const $ = id =>")
    s.part("course", "native", "// Never issue a personal request", "function instanceRow(item)")
    for name, line in (
        ("button", "  practiceButton(row,item);"),
        ("focus", """action==='practice' ? '[data-action="practice"]' : """),
        ("sync", "  syncPractice();"),
        ("observe", "    practice.observe(response.queue,response.runs);"),
        ("issued", "  const acknowledge=practice.issued(command,!!pending);"),
        ("accepted", "    acknowledge?.(reply);"),
        ("result", "    observeResult(queue,run,reply).catch(practiceError);"),
        ("bind", "  bindPractice();"),
        ("hide", "    hidePractice();"),
    ):
        s.part("course", name, line)


def _network(s):
    s.part("course", "clear", "\n  clearCourseServer();")
    s.part("course", "compatible", "  if(value.compatible) {", "  result.hidden=false;")
    s.part("course", "verify", "// This is an opt-in, read-only recheck.", "async function request(server='')")


def _styles(s):
    # Plot/legend, panels, typography and responsive shell are shared.
    s.part("publications", "paperscss", "\n#papers{", ".bar,.brand,nav,")
    s.part("publications", "signalscss", ".signalNext{", "\ndialog{")
    s.part("course", "practicecss", "#instances [data-action=practice]{", "#labControl .link{")
    s.part("control", "dispatchcss", ".dispatchBar,.setup,.launch,", "@media(max-width:1050px)")
    s.part("control", "tablet", "  #instances>li{grid-template-columns:1fr 1.55fr}", "  .lab{grid-template-columns:1fr}")
    s.part("control", "phone", "  #instances>li{grid-template-columns:minmax(0,1fr)}", "  .wrap{width:92%}")
    s.part("control", "compact", "  #designerTitle{font-size:16px}", "  nav a{font-size:12px}")


def split(files: dict[str, bytes]) -> dict[str, dict[str, bytes]]:
    """Partition a complete alias-to-bytes snapshot without file or network I/O."""
    allowed = {alias for aliases in _GROUPS.values() for alias in aliases}
    if files.keys() != allowed:
        raise ValueError(f"unexpected Portal.qrc inventory: {sorted(files.keys() ^ allowed)}")
    groups = {name: {} for name in _GROUPS}
    transform = {"index.html": _html, "portal.js": _portal, "portal.css": _styles,
                 "guide.js": _guide, "iris.js": _iris, "course.js": _course,
                 "dispatch.js": _dispatch, "network.js": _network}
    for group, aliases in _GROUPS.items():
        for path in aliases:
            data = files[path]
            if b"@@NM(" in data:
                raise ValueError(f"{path}: reserved package marker")
            if path in transform:
                source = _Source(path, data, groups)
                transform[path](source)
                data = source.text.encode("utf-8")
            groups[group][path] = data
    return groups
