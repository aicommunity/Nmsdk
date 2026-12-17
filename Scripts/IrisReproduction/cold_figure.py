"""Redraw the recorded branch decisions from the exported iteration table."""

import csv
from hashlib import sha256
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

folder = Path("Reports/StructTrainClassic/IrisColdPanel")


def plot(records, dest):
    ink = "#182F44"
    minor = "#466178"
    fig = plt.figure(figsize=(12, 5.75), dpi=140, facecolor="white")
    plt.rcParams.update(
        {
            "font.family": "DejaVu Sans",
            "text.color": ink,
            "axes.labelcolor": minor,
            "xtick.color": minor,
            "ytick.color": minor,
        }
    )
    fig.text(
        0.055,
        0.91,
        "Iris № 129   /   Выбор длины третьего дендрита",
        weight="bold",
        fontsize=18,
    )
    fig.text(
        0.055,
        0.842,
        "Один такт на калибровочном входе меняет решение на шестой итерации. Оба расчёта завершаются на 26-й.",
        fontsize=11,
        color=minor,
    )
    left = fig.add_axes([0.09, 0.21, 0.38, 0.48])
    right = fig.add_axes([0.576, 0.21, 0.38, 0.175])
    upper = fig.add_axes([0.576, 0.51, 0.38, 0.18])
    for ax, title in (
        (left, "Рассогласование пиков, мс"),
        (right, "Длина третьего дендрита, сегменты"),
        (upper, "Число синапсов на третьем дендрите"),
    ):
        ax.set_title(title, loc="left", fontsize=12, weight="bold", color=ink, pad=14)
        ax.spines[:].set_visible(False)
        ax.tick_params(length=0, pad=6, labelsize=9)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#DFE7EF")
        ax.set_xlabel("Номер итерации", fontsize=10, labelpad=9)
    left.axhspan(-5, 5, color="#E8F4F4", zorder=-1)
    left.axhline(0, color="#98ABBA", lw=0.8)
    left.set(ylim=(-8, 8), xlim=(4.5, 7.5), xticks=[5, 6, 7], yticks=[-5, 0, 5])
    right.set(
        ylim=(0, 7),
        xlim=(1, 28),
        xticks=[1, 5, 10, 15, 20, 26],
        yticks=[0, 3, 6],
    )
    upper.set(ylim=(0, 15), yticks=[0, 6, 12], xlim=(1, 28), xlabel="", xticks=[])
    for pick, key, c, color, style in [
        (0, "129-historical", 601, "#006C77", "o"),
        (1, "129-historical-clock128", 600, "#BB4D15", "s"),
    ]:
        group = [r for r in records if r["run"] == key]
        assert len(group) == 26

        def value(field, r):
            return int(r[field].split()[2])

        fig.text(
            0.09 + 0.46 * pick,
            0.78,
            ("●" if not pick else "■") + f"  Фронт на такте {c}",
            color=color,
            fontsize=11,
            weight="bold",
        )
        vals = [value("dt_ticks", r) / 2 for r in group[4:7]]
        x = [5, 6, 7]
        left.plot(
            x,
            vals,
            marker=style,
            lw=1.6,
            ms=6,
            color=color,
            markeredgecolor="white",
            markeredgewidth=0.8,
        )
        for t, y in zip(x, vals):
            left.annotate(
                f"{y:+.1f}".replace(".", ","),
                (t, y),
                xytext=(
                    [(-12, 10), (0, 15), (-12, 10)]
                    if not pick
                    else [(-14, -16), (12, -16), (12, -16)]
                )[t - 5],
                textcoords="offset points",
                ha="center",
                color=color,
                size=10,
                weight="bold",
            )
        for field in ("D", "S"):
            values = [value(field, r) for r in group]
            axis = upper if field == "S" else right
            axis.step(
                range(1, 27),
                values,
                where="post",
                color=color,
                linestyle="--" if pick else "-",
                lw=2,
            )
            axis.text(
                26.45,
                values[-1],
                str(values[-1]),
                ha="left",
                va="center",
                color=color,
                weight="bold",
                fontsize=10,
            )
    fig.text(
        0.055,
        0.038,
        "Слева показана разность времени пиков на пятой и третьей сомах. Заливка отмечает допустимые ±5 мс.",
        color=minor,
        fontsize=10,
    )
    fig.savefig(dest)
    plt.close(fig)


if __name__ == "__main__":
    with (folder / "iterations.csv").open(encoding="utf-8-sig") as src:
        plot(list(csv.DictReader(src)), folder / "iris129.png")

    entries = [
        f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n"
        for p in sorted(folder.iterdir())
        if p.is_file() and p.suffix in {".md", ".csv", ".json", ".png"}
    ]
    (folder / "SHA256SUMS").write_bytes("".join(entries).encode())
