"""Read the 14 complete author records. The trailing zero in the header is not a response."""

from pathlib import Path


def author():
    raw = Path(__file__).resolve().parents[2] / Path(
        "Docs/ClassicStructTrainExperiments/Эксперименты/Исследование/0 на 1+4 для 150 примеров"
    )
    for i in range(1, 15):
        lines = (raw / f"output_data{i}.txt").read_text().splitlines()
        head = list(map(int, lines[0].split()))
        assert (
            len(head) == 11
            and head[10] == 0
            and len(lines) == 151
            and set(lines[1:]) == {"0", "1"}
        )
        yield {"D": head[:5], "S": head[5:10], "bits": "".join(lines[1:])}
