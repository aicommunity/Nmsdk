#!/usr/bin/env bash
set -euo pipefail
case "$(hostname)" in
 M40) source env12/bin/activate; space=50 ;;
 user-X99) space=32 ;;
 *) exit 2 ;;
esac
test "$(df -BG --output=avail . | tail -1 | tr -dc 0-9)" -gt "$space"
export PYTHONDONTWRITEBYTECODE=1 OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1
date -u; hostname; df -h .; g++ --version
python3 -c 'import numpy,scipy,sys; print(sys.version,numpy.__version__,scipy.__version__); assert __debug__'
cd tools
opts=(-std=c++17 -Wall -Wextra -Werror -pedantic -O2)
for src in controller bridge presentation sequence group register response gradient; do
  out=$src
  if [[ "$src" == bridge ]]; then out=signals; fi
  g++ "${opts[@]}" -fPIC -shared "$src.cpp" -o "$out.so"
done
for pair in register:REGISTER response:LINE gradient:GRADIENT; do
  src=${pair%:*}
  g++ "${opts[@]}" "-DCHECK_${pair#*:}" "$src.cpp" -o "test_$src"
  "./test_$src"
done
python3 -c 'import coupled,combined;print("U10 U11 imports OK")'
