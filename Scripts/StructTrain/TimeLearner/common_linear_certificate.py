"""Small exact lower bounds for recorded linear development constraints.

Each row represents constant + coefficients @ point >= 0. Start with
coordinate lower bounds, then add only the cuts needed by the application.
All operations refer to the supplied coefficients (including rounded
binary floats). The caller must check omitted rows and the finite model.
"""
from dataclasses import dataclass
from fractions import Fraction

from .common_affine_region import _scalar


@dataclass(frozen=True)
class Minimum:
    point: tuple[Fraction, ...]
    rows: tuple[int, ...]
    multipliers: tuple[Fraction, ...]


def _solve(matrix, rhs):
    """Solve a small nonsingular square system by rational elimination."""
    aug = [list(row) + [b] for row, b in zip(matrix, rhs)]
    for j in range(len(aug)):
        pivot = next((k for k in range(j, len(aug)) if aug[k][j]), None)
        if pivot is None:
            raise ArithmeticError("singular constraint basis")
        aug[j], aug[pivot] = aug[pivot], aug[j]
        scale = aug[j][j]
        aug[j] = [x / scale for x in aug[j]]
        for k, row in enumerate(aug):
            if k != j and row[j]:
                aug[k] = [x - row[j] * y for x, y in zip(row, aug[j])]
    return tuple(row[-1] for row in aug)


def minimize_last(lower, cuts, *, max_pivots=64):
    """Minimize the last coordinate. Return None only on infeasibility.

    Row numbers start with the coordinate lower bounds in natural order.
    A nonnegative weighted sum of the returned rows is exactly the last
    coordinate minus its minimum. The pivot limit raises on exhaustion.
    """
    lower = tuple(map(_scalar, lower))
    n = len(lower)
    if not n or type(max_pivots) is not int or max_pivots < 0:
        raise ValueError("need a dimension and a nonnegative pivot budget")
    rows = [(-v, *(Fraction(int(j == i)) for j in range(n)))
            for i, v in enumerate(lower)]
    for cut in cuts:
        row = tuple(map(_scalar, cut))
        if len(row) != n + 1:
            raise ValueError("constraint dimension mismatch")
        rows.append(row)
    objective = rows[n - 1][1:]
    basis = list(range(n))
    # Dual simplex. Use least-index entering and leaving choices on ties.
    for step in range(max_pivots + 1):
        normals = [rows[j][1:] for j in basis]
        transpose = tuple(zip(*normals))
        point = _solve(normals, [-rows[j][0] for j in basis])
        weights = _solve(transpose, objective)
        if min(weights) < 0:
            raise ArithmeticError("infeasible dual basis")
        for idx, row in enumerate(rows):
            if row[0] + sum(x * a for x, a in zip(point, row[1:])) < 0:
                break
        else:
            return Minimum(point, tuple(basis), weights)
        direction = _solve(transpose, rows[idx][1:])
        ratios = [(weights[i] / d, basis[i], i)
                  for i, d in enumerate(direction) if d > 0]
        if not ratios:
            # The violated row cannot increase on the current feasible cone.
            return None
        if step == max_pivots:
            raise RuntimeError("linear bound pivot budget exhausted")
        basis[min(ratios)[2]] = idx
