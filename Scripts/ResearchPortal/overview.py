"""Render the internal progress page from the validated ledger, without editing acceptance."""
import argparse
from collections import Counter
import json
import re
import sys

import progress


STATUS = {"planned": "запланировано", "running": "в работе", "review": "на проверке",
          "passed": "пройдено", "failed": "ошибка", "skipped": "пропущено",
          "missing": "нет данных", "blocked": "есть препятствие"}


REPORT_LABELS = {
    "Transfer.md": "наблюдения",
    "Delivery.md": "результаты испытаний",
    "ExamplePlots.md": "графики двух примеров",
    "Components.md": "выбор компонентов и проверку штатных примеров",
    "RecorderCost.md": "замеры Fig5 с записью данных и без неё",
    "NetworkTrials.md": "сетевые испытания",
    "IndependentReview.md": "порядок независимой проверки",
    "LessonReview.md": "результаты проверки заданий",
    "IrisPairs.md": "сравнение входов и решений в задании 30.05",
    "EditionTransfer.md": "переход между версиями",
    "ActualTransfer.md": "перенос проектов из 1.2.4.2",
    "RegisteredUpgrade.md": "два проекта из зарегистрированной версии 1.2.2.0",
    "ProjectReopening.md": "повторное открытие проектов",
    "ComponentTrials.md": "испытания отдельных компонентов",
    "ExampleSet.md": "состав примеров",
    "Standalone.md": "автономную установку",
    "WebParts.md": "разделы портала",
    "Modular.md": "выборочную установку",
    "LinuxStartup.md": "единый комплект для трёх выпусков Ubuntu",
    "InstalledLauncher.md": "запуск без установочного носителя",
    "WindowsDeveloper.md": "проверка Developer в Windows",
    "InstalledPractice.md": "занятие 10 после установки",
    "CoherentBuild.md": "сборки из одного снимка",
    "InstallationChecks.md": "сокращённый порядок проверок",
    "DeveloperRelink.md": "повторная сборка Developer в Linux",
    "DeveloperTools.md": "сборка учебного класса на трёх Ubuntu",
    "QtDeployment.md": "проверка графических модулей Qt",
}


def link_reports(reason, folder):
    """Match whole report names once. Several valid reports end in Transfer.md."""
    def link(match):
        name = match[0]
        if name in REPORT_LABELS and (folder / name).is_file():
            return f"[{REPORT_LABELS[name]}]({name})"
        return name

    return re.sub(r"(?<![\w./\\-])(?<!\]\()[A-Za-z][A-Za-z0-9_-]*\.md(?![\w/\\-]|\.\w)", link, reason)


def cell(text):
    return " ".join(text.split()).replace("|", "\\|")


def reports(stage, folder):
    links = {}
    for item in stage["checks"]:
        if item["status"] != "passed":
            continue
        evidence = json.loads((folder / item["evidence"]["file"]).read_bytes())
        key = evidence["report"]
        links.setdefault(key, []).append(item["id"].split(".")[1])
    return ", ".join(f"[{'/'.join(refs)}]({path})" for path, refs in links.items()) or "—"


def render(index, folder=progress.DOC):
    excluded = [c for stage in index.values() for c in stage["checks"] if progress.deferred(c)]
    if excluded:
        index = {k:dict(stage, checks=[c for c in stage["checks"] if not progress.deferred(c)])
                 for k,stage in index.items() if not all(progress.deferred(c) for c in stage["checks"])}
    counts = Counter(item["status"] for stage in index.values() for item in stage["checks"])
    accepted = sum(bool(stage.get("accepted")) for stage in index.values())
    nt = sum(counts.values())
    lines = ["# Готовность исследовательского портала NeuroModeler", "", "## RU", "",
             f"Принято **{accepted} из {len(index)} этапов**. Пройдено **{counts['passed']} из {nt} проверок**. "
             "Доли отражают выполнение критериев. Трудоёмкость оставшихся работ по ним оценить нельзя.", "",
             "### Состояние этапов", "",
             "Номера в последнем столбце ведут к отчётам пройденных проверок внутри этапа. "
             "В [реестре](plan.json) приведены условия приёмки и ссылки на протоколы.", "",
             "| № | Этап | Принят | Проверок пройдено | Отчёты |", "| --- | --- | --- | ---: | --- |"]
    if excluded:
        lines[4:4] = ["Текущий план завершается на develop2. [Границы технической приёмки](TechnicalAcceptance.md).", ""]
    for sid, stage in sorted(index.items()):
        ok = "да" if stage.get("accepted") else "нет"
        done = sum(c["status"] == "passed" for c in stage["checks"])
        lines.append(f"| {sid} | {cell(stage['title'])} | {ok} | {done}/{len(stage['checks'])} | "
                     f"{reports(stage, folder)} |")
    for sid, stage in sorted(index.items()):
        if stage.get("accepted"):
            continue
        lines += ["", f"### {sid}. {stage['title']}", ""]
        waiting = [s for s in stage["requires"] if not index[s].get("accepted")]
        if waiting:
            label = "этап " if len(waiting) == 1 else "этапы "
            lines += ["Для приёмки требуется завершить " + label + ", ".join(waiting) + ".", ""]
        pending = [c for c in stage["checks"] if c["status"] != "passed"]
        if not pending:
            lines += ["Все проверки пройдены. Решение о приёмке ещё не внесено в реестр."]
        for item in pending:
            reason = link_reports(item.get("reason", "").strip(), folder)
            detail = " " + reason if reason else ""
            lines.append(f"- **{item['id']}** {item['name']} ({STATUS[item['status']]}).{detail}")
    if excluded:
        lines += ["", "### Вне текущего плана", "",
                  "Испытания на чистых системах отложены. Исключённые пункты не засчитаны как пройденные.", ""]
        lines.extend(f"- **{c['id']}** {c['name']}. {c['reason']}" for c in excluded)
    lines += ["", "### Как проверить сводку", "",
              "Из корня Nmsdk запустите следующие команды.", "",
              "```sh", "python -B Scripts/ResearchPortal/progress.py --sources",
              "python -B Scripts/ResearchPortal/overview.py --check", "```", "",
              "Первая команда проверяет реестр, отчёты и версии подмодулей. Вторая сверяет сводку. "
              "После изменения реестра обновите страницу командой "
              "`python -B Scripts/ResearchPortal/overview.py --write`. "
              "Для этапа 14 выбирайте [объём проверки по характеру изменения](InstallationChecks.md). "
              "Решение о публикации принимается отдельно.", "", "## EN", "",
              f"The [ledger](plan.json) records {accepted} accepted stages out of {len(index)} "
              f"and {counts['passed']} passed checks out of {nt}. "
              "The table links to the reports for completed checks. The remaining items are grouped by stage. "
              "Run the two commands above to verify the ledger and this page. "
              "The counts do not estimate remaining effort or grant release approval.", ""]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true", help="compare the checked-in page")
    mode.add_argument("--write", action="store_true", help="refresh Docs/ResearchPortal/Progress.md")
    args = parser.parse_args()
    file = progress.DOC / "Progress.md"
    try:
        index = progress.validate(json.loads((progress.DOC / "plan.json").read_bytes()))
        content = render(index)
        if args.check:
            progress.require(file.read_text(encoding="utf-8") == content, "Progress.md differs from plan.json")
        elif args.write:
            progress.require(not file.is_symlink() and file.resolve().parent == progress.DOC.resolve(),
                             "Invalid page destination")
            file.write_text(content, encoding="utf-8", newline="\n")
        else:
            print(content, end="")
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(error, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
