"""Plot measured graph sizes and the two branch decisions that separate the seeds."""

import csv

import matplotlib

matplotlib.use("Agg")
import sys

import matplotlib.pyplot as plt
import numpy as np
from check import work
from matplotlib.patches import Rectangle
from matplotlib.ticker import MaxNLocator
from train_evidence import dest

source = dest if not sys.argv[1:] else work / "draft"


def read_rows(name):
    with (source / (name + ".csv")).open(encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def seq(rows, field, n):
    return [int(r[field].split()[n - 1]) for r in rows]


ink = "#17354B"
teal = "#007967"
ochre = "#AD4824"
grid = "#DDE6EB"
plt.rcParams.update(
    {
        "text.color": ink,
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.labelcolor": ink,
        "axes.titlecolor": ink,
        "xtick.color": ink,
        "ytick.color": ink,
        "axes.edgecolor": grid,
        "axes.spines.right": False,
        "axes.spines.top": False,
    }
)
stages = read_rows("structures")
current = [r for r in stages if r["run"] == "modern"]
old = [r for r in stages if r["run"] == ("order" if source != dest else "order150")]
assert len(old) == len(current) == 14
fig, axes = plt.subplots(2, 1, figsize=(12, 7))
fig.subplots_adjust(left=0.11, right=0.97, top=0.766, bottom=0.15, hspace=0.57)
fig.text(
    0.032,
    0.93,
    "Обучение № 51 → 61   /   Структура в конце каждого этапа",
    weight="bold",
    fontsize=17,
)
fig.text(
    0.033,
    0.89,
    "В ячейках — значения, полученные обучением с историческим порядком. Все они совпали с архивом.",
    fontsize=11,
)
for ax, key, title in zip(
    axes, ["D", "S"], ["Длина дендрита, сегменты", "Число возбуждающих синапсов"]
):
    ax.set_xlim(0, 14)
    ax.set_ylim(4, 0)
    ax.set_xticks(np.arange(14) + 0.5, range(1, 15))
    ax.set_yticks(np.arange(4) + 0.5, [f"{key}{k}" for k in range(1, 5)])
    ax.xaxis.tick_top()
    ax.tick_params(length=0, pad=6)
    ax.set_title(title, loc="left", pad=26, weight="bold", fontsize=12)
    for i, (orig, new) in enumerate(zip(old, current)):
        vals = list(map(int, orig[key].split()))
        assert orig[key] == orig["archive_" + key]
        for j, (val, val2) in enumerate(zip(vals[:4], map(int, new[key].split()))):
            diff = val2 - val
            ax.add_patch(
                Rectangle(
                    (i, j),
                    1,
                    1,
                    facecolor="#FFF0E1" if diff else "#E4F3F0",
                    edgecolor="white",
                    linewidth=2,
                )
            )
            ax.text(
                i + 0.50,
                j + (0.38 if diff else 0.50),
                str(val),
                size=12,
                weight="bold",
                ha="center",
                va="center",
                color=teal,
            )
            if diff:
                ax.text(
                    i + 0.50,
                    j + 0.76,
                    f"{diff:+d}",
                    color=ochre,
                    size=9,
                    weight="bold",
                    ha="center",
                    va="center",
                )
fig.text(
    0.035,
    0.075,
    "Число со знаком показывает разницу при современном порядке. Зелёный фон означает совпадение обоих расчётов.",
    fontsize=10,
)
fig.text(
    0.035,
    0.039,
    "Столбцы 1–14 — этапы дообучения. Калибровочная ветвь на каждом этапе имеет один сегмент и один синапс.",
    fontsize=10,
)
fig.savefig(source / "structures.png", dpi=180)
plt.close(fig)

steps = read_rows("iterations")
fig, axes = plt.subplots(2, 2, figsize=(11, 6.6), sharex=True)
fig.subplots_adjust(
    left=0.089, right=0.97, top=0.78, bottom=0.145, hspace=0.21, wspace=0.18
)
fig.text(
    0.035, 0.927, "Обучение № 51   /   Выбор длины ветви", weight="bold", fontsize=17
)
for col, branch in enumerate([2, 4]):
    axes[0, col].set_title(
        "Дендрит " + str(branch), weight="bold", fontsize=12, loc="left"
    )
    for key, label, color, marker in [
        ("modern-cold", "Современный порядок", ochre, "s"),
        ("order-cold", "Исторический порядок", teal, "o"),
    ]:
        cut = [r for r in steps if r["run"] == key and 9 <= int(r["iteration"]) <= 15]
        it = [int(r["iteration"]) for r in cut]
        for j, (field, scale) in enumerate([("D", 1), ("dt_ticks", 0.5)]):
            ax = axes[j, col]
            ax.plot(
                it,
                np.array(seq(cut, field, branch)) * scale,
                marker=marker,
                ms=6,
                lw=2,
                ls="--" if color == ochre else "-",
                label=label,
                c=color,
            )
            ax.grid(True, color=grid, linewidth=0.7)
            ax.set_axisbelow(True)
            ax.set_xticks(range(9, 16))
            if j:
                ax.axhline(0, color=ink, lw=0.75)
            else:
                ax.yaxis.set_major_locator(MaxNLocator(integer=True))
    axes[1, col].set_xlabel("Итерация")
axes[0, 0].set_ylabel("Длина, сегменты")
axes[1, 0].set_ylabel("t₅ − tᵢ, мс")
fig.legend(
    *axes[0, 0].get_legend_handles_labels(),
    loc="upper left",
    bbox_to_anchor=(0.027, 0.91),
    ncol=2,
    frameon=False,
)
fig.text(
    0.035,
    0.041,
    "Положительная разность означает, что пик на исследуемой ветви наступил раньше калибровочного.",
    size=10,
)
fig.savefig(source / "decisions.png", dpi=180)
plt.close(fig)
