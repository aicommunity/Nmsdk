"""U05.08. Apply the panel definitions before importing any U05.05 analysis modules."""
import os
from pathlib import Path


PANELS = {"old": (1, (104, 301, 191, 477)),
          "edge": (5, (101, 284, 186, 479)),
          "equal": (9, (132, 363, 242, 458)),
          "new01": (13, (151, 422, 195, 330)),
          "new02": (17, (121, 423, 190, 295))}
GAINS = {"D": None, "I12": 1.2, "I16": 1.6, "C12": 1.2, "C16": 1.6,
         "A12": 1.2, "A16": 1.6, "M12": 1.2, "M16": 1.6, "Q12": 1.2, "Q16": 1.6}
IDS = tuple(f"{code}{i:02d}" for code in GAINS for i in range(1, 21))
PRIOR = Path("../U05-07/work/series07")
CONTROLS = ("D", "I12", "I16", "C12", "C16")
REUSED = {f"{code}{i:02d}" for code in CONTROLS for i in range(1, 21)}


def centers(i):
    """Same convention as Stem, extended from four to five panels."""
    if not 1 <= i <= 20:
        raise ValueError(f"target index outside U05.08: {i}")
    start, cycle = tuple(PANELS.values())[(i-1)//4]
    return dict(enumerate(zip(cycle, cycle[1:]+cycle[:1]), start))


def compare_to_direct(models, partial):
    """Only delay lengths may differ from the D reference of the same example."""
    from audit import require
    missing = []
    for key, row in models.items():
        direct = models.get("D"+key[-2:])
        if direct is None:
            require(partial, f"{key} direct control missing")
            missing.append(key)
            continue
        require(row["bounds"][0] == direct["bounds"][3], f"{key} fixed threshold differs from D")
        for p, q in zip(row["paths"], direct["paths"], strict=True):
            require(p[:4] == q[:4], f"{key} changed address, lag, dendrite or contacts")
    return missing


class ProbeFolder:
    """Select the part of Stem/growth.check without the obsolete U05.04 branch.

    The checker reserves slots 01..08 for U05.04, so shift its index and cycle
    table together. File access and the keys recorded by growth.main use the
    actual unshifted paths. verify.py checks U05.07 separately, in full.
    """
    def __init__(self, path):
        self.path = path
        self.name = f"D{int(path.name[-2:])+8:02d}"

    def __truediv__(self, name):
        return self.path/name


def check_growth(folder):
    import growth
    cycles = growth.CYCLES
    try:
        growth.CYCLES = (None, None)+cycles
        return growth._original_check(ProbeFolder(folder))
    except Exception as exc:
        raise ValueError(f"{folder.name}: {exc}") from exc
    finally:
        growth.CYCLES = cycles


def configure():
    for var in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
        os.environ[var] = "1"
    import audit
    audit.PANELS = tuple(PANELS)
    audit.CYCLES = tuple(cycle for _, cycle in PANELS.values())
    audit.GAINS = GAINS
    audit.IDS = IDS
    audit.centers = centers
    audit.compare_to_direct = compare_to_direct

    import grid
    grid.PANELS = PANELS
    grid.GAINS = GAINS

    import growth
    growth.CYCLES = audit.CYCLES
    growth.IDS = tuple(k for k in IDS if k.startswith("D"))
    if not hasattr(growth, "_original_check"):
        growth._original_check = growth.check
    growth.check = check_growth

    import measure
    measure.centers = centers
    measure.GAINS = GAINS
    measure.PANELS = audit.PANELS
    measure.IDS = IDS
