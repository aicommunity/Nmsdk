#!/bin/bash
# Собрать программу расчёта на сервере и выполнить во временном каталоге.
# remote.sh <узел> <потоки> <программа.cpp> <вход> <каталог результата> [аргументы]
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); node=$1; th=$2; src=$3; inp=$4; out=$5; shift 5; mkdir -p "$out"
ssh=(ssh -o BatchMode=yes -o ConnectTimeout=8); [ "$node" = 17 ] && ssh+=(-J user@10.245.1.11)
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT; mkdir "$work/in"; cp "$here"/*.hpp "$src" "$work/in"; cp "$inp" "$work/in/input.txt"
tar -C "$work/in" -czf - . | "${ssh[@]}" "user@10.245.1.$node" "set -e; d=\$(mktemp -d /tmp/tl-audit-XXXXXX); trap 'rm -rf \$d' EXIT; cd \$d; tar xzf -; mkdir out; \
g++ -std=c++17 -O3 -march=native -fopenmp $(basename "$src") -o run >&2; cd out; OMP_NUM_THREADS=$th nice -n 10 ../run $* < ../input.txt > stdout.csv; tar czf - ." | tar -C "$out" -xzf -
