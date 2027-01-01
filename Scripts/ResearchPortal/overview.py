"""Render the internal progress page from the validated ledger, without editing acceptance."""
import argparse
from collections import Counter
import json
import sys

import progress


STATUS = {"planned": "запланировано", "running": "в работе", "review": "на проверке",
          "passed": "пройдено", "failed": "ошибка", "skipped": "пропущено",
          "missing": "нет данных", "blocked": "есть препятствие"}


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
            reason = item.get("reason", "").strip()
            for name in ("Transfer.md", "Delivery.md", "Components.md", "NetworkTrials.md", "IndependentReview.md"):
                if name in reason and (folder / name).is_file():
                    label = {"Transfer.md": "наблюдения", "Delivery.md": "результаты испытаний",
                             "Components.md": "выбор компонентов и проверку штатных примеров",
                             "NetworkTrials.md": "сетевые испытания",
                             "IndependentReview.md": "порядок независимой проверки"}[name]
                    reason = reason.replace(name, f"[{label}]({name})")
            detail = " " + reason if reason else ""
            lines.append(f"- **{item['id']}** {item['name']} ({STATUS[item['status']]}).{detail}")
    lines += ["", "### Как проверить сводку", "",
              "Из корня Nmsdk запустите следующие команды.", "",
              "```sh", "python -B Scripts/ResearchPortal/progress.py --sources",
              "python -B Scripts/ResearchPortal/overview.py --check", "```", "",
              "Первая команда проверяет реестр, отчёты и версии подмодулей. Вторая сверяет сводку. "
              "После изменения реестра обновите страницу командой "
              "`python -B Scripts/ResearchPortal/overview.py --write`. "
              "Для новых испытаний установки используйте [программу проверок](Delivery.md). "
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
