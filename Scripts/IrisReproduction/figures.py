from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

out = Path("Reports/StructTrainClassic/EremenkoReproduction")


def data(name):
    return np.genfromtxt(
        out / name, names=True, encoding="utf-8-sig", delimiter=",", dtype=None
    )


blue = "#225594"
red = "#BC4D33"
green = "#00776D"
dark = "#15364C"
plt.rcParams.update(
    {
        "font.size": 10,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.labelcolor": dark,
        "axes.edgecolor": "#C3CED7",
        "text.color": dark,
        "xtick.color": dark,
        "ytick.color": dark,
        "axes.titleweight": "bold",
        "legend.frameon": False,
        "axes.grid": True,
        "grid.alpha": 0.22,
        "lines.linewidth": 2.2,
    }
)


def save(fig, key):
    fig.savefig(out / (key + ".png"), dpi=185, bbox_inches="tight", pad_inches=0.09)
    plt.close(fig)


z = data("signal51.csv")
fig, axes = plt.subplots(1, 2, figsize=(10.2, 3.8), layout="constrained")
for label, color, key in [("4 синапса", blue, "old"), ("22 синапса", red, "head")]:
    axes[0].plot(z["ms"], z[key + "_nS"], color=color, label=label)
    pre = z["tick"] <= 659
    axes[1].plot(z["ms"][pre], z[key + "_ltz"][pre], color=color, label=label)
axes[0].set(
    xlim=(249, 266),
    ylim=(-0.4, 26),
    title="Проводимость первой ветви",
    ylabel="Сумма проводимостей, нСм",
)
axes[1].set(
    xlim=(302, 335),
    ylim=(0.006, 0.012),
    title="Потенциал пороговой зоны",
    ylabel="Потенциал, отн. ед.",
)
axes[1].axhline(0.0115, color=dark, linestyle="--", linewidth=1.3, label="Порог 0,0115")
axes[1].scatter([329], [z["head_ltz"][658]], s=37, color=red)
axes[1].annotate(
    "Разряд в 329 мс",
    xy=(329, 0.0115),
    xytext=(314, 0.0088),
    arrowprops={"arrowstyle": "->", "color": dark},
)
for i, ax in enumerate(axes):
    ax.set_xlabel("Время, мс")
    ax.legend(loc="upper right" if i == 0 else "lower right")
save(fig, "wave")
v = data("objects.csv")
fig, axes = plt.subplots(
    2,
    1,
    figsize=(10.2, 4.4),
    layout="constrained",
    gridspec_kw={"height_ratios": [3, 1.1]},
    sharex=True,
)
for ax in axes:
    ax.axvspan(50.5, 100.5, color="#DAF1EB")
a = axes[0]
for k, col, label in [("peak4", blue, "4 синапса"), ("peak22", red, "22 синапса")]:
    a.scatter(v["id"], v[k], s=12, color=col, label=label)
a.axhline(0.0115, color=dark, linestyle="--", linewidth=1.3, label="Порог")
a.set(
    xlim=(0, 151),
    ylabel="Максимум, отн. ед.",
    title="Расчётный максимум без сброса при разряде",
)
a.legend(loc="lower right", ncol=3, fontsize=9)
a = axes[1]
for i, k in enumerate(["archive", "current", "reconstruction"]):
    a.vlines(
        v["id"][v[k] == 1],
        2 - i - 0.38,
        2 - i + 0.38,
        color=[blue, red, green][i],
        linewidth=2.2,
    )
a.set(
    yticks=[0, 1, 2],
    yticklabels=["Реконструкция", "Сейчас", "Архив 2026"],
    xticks=[1, 25, 50, 61, 75, 100, 125, 150],
    xlabel="Номер Iris. Зелёным выделен второй класс. Штрих означает срабатывание.",
)
save(fig, "objects")
v = data("stages.csv")
fig, axes = plt.subplots(
    1,
    2,
    figsize=(10.2, 3.9),
    layout="constrained",
    gridspec_kw={"width_ratios": [1.4, 1]},
)
a = axes[0]
for k, col, label in [
    ("paper", green, "Ерёменко и реконструкция"),
    ("current", red, "Текущий алгоритм"),
    ("frozen", blue, "Только размеры из архива"),
]:
    a.plot(v["stage"], v[k], ".-", color=col, label=label, linewidth=1.8)
a.set(
    xticks=range(1, 15),
    ylabel="Ошибки из 150",
    xlabel="Этап",
    title="Последовательное обучение",
)
a.annotate("8", xy=(6, 8), xytext=(6, 2), ha="center", color=green)
a.legend(loc="upper left", fontsize=8.5)
a = axes[1]
heights = [
    sum(v[x])
    for x in ("changes_fixed", "changes_lag", "changes_rounded_lag", "changes_final")
]
a.barh([3, 2, 1, 0], heights, color=[blue, blue, blue, green], height=0.57)
for i, n in enumerate(heights):
    a.text(n + 1.2, 3 - i, str(n), va="center", fontweight="bold")
a.set(
    yticks=[3, 2, 1, 0],
    yticklabels=["Только размеры", "+ такт на сегмент", "+ округление", "+ 1333 такта"],
    xlabel="Различия из 2100 решений",
    title="Сравнение с авторским архивом",
    xlim=(0, 88),
)
save(fig, "epochs")
