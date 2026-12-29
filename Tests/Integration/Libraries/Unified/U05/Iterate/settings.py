"""U05.06 panel and condition definitions shared by the independent checks."""
import os


PANELS = {"old": (1, (104, 301, 191, 477)),
          "new01": (5, (101, 284, 186, 479)),
          "new02": (9, (132, 363, 242, 458))}
GAINS = {"D": None, "R12": 1.2, "R16": 1.6, "I12": 1.2,
         "I16": 1.6, "P12": 1.2, "P16": 1.6}
IDS = tuple(f"{code}{i:02d}" for code in GAINS for i in range(1, 13))


def configure():
    """Call before importing the original U05.05 modules in each entry point."""
    for var in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
        os.environ[var] = "1"
    import audit
    audit.PANELS = tuple(PANELS)
    audit.CYCLES = tuple(cycle for _, cycle in PANELS.values())
    audit.GAINS = GAINS
    audit.IDS = IDS

    import grid
    grid.PANELS = PANELS
    grid.GAINS = GAINS

    import growth
    growth.CYCLES = audit.CYCLES
    growth.IDS = tuple(k for k in IDS if k.startswith("D"))

    import measure
    measure.GAINS = audit.GAINS
    measure.PANELS = audit.PANELS
    measure.IDS = IDS
