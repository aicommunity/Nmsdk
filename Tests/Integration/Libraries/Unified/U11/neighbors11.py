"""Complete the U11.01 native neighbour grid without replacing any initial records."""
import sys
from inspect10 import Audit
from markers import LO, HI, detector, output, stimulus


def check(action):
    audit = Audit()
    for k in (LO, 72, HI):
        for a in (63, 105, 147):
            for d in (k-1, k, k+1):
                b = a+d
                expected = [b+26] if d == k else []
                assert list(output(k, a, b)) == expected
                audit.add(detector(k), stimulus(a, b), expected)
    audit.close(action, "check")


if __name__ == "__main__":
    check(sys.argv[1])
