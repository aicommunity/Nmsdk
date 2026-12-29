#!/usr/bin/env bash
# Copy only the 36 named controls from the verified U05.06 data.
set -euo pipefail
out=work/series07
prior=../U05-06/work/series06
case "$(hostname)" in
 M40) previous=trace.sha256 ;;
 user-X99) previous=../series06.sha256 ;;
 *) exit 2 ;;
esac
test ! -e "$out"
sha256sum --quiet -c pre.sha256
sha256sum --quiet -c protocol/previous.sha256
(cd "$prior" && sha256sum --quiet -c "$previous")
mkdir "$out"
for id in D{01..12} I12{01..12} I16{01..12}; do
    mkdir "$out/$id"
    cp "$prior/$id"/*.{txt,tsv} "$out/$id/"
done
(cd "$out" && sha256sum [DI]*/*.{tsv,txt} >../part00.sha256)
test "$(wc -l <work/part00.sha256)" = 264
(cd "$prior" && sha256sum --quiet -c ../../../U05-07/work/part00.sha256)
