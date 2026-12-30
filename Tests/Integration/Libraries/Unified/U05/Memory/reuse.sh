#!/usr/bin/env bash
# Copy only the 60 named controls from the verified U05.08 data.
set -euo pipefail
out=work/series09
prior=../U05-08/work/series08
case "$(hostname)" in
 M40) previous=trace.sha256 ;;
 user-X99) previous=../series08.sha256 ;;
 *) exit 2 ;;
esac
test ! -e "$out"
sha256sum --quiet -c pre.sha256
sha256sum --quiet -c protocol/previous.sha256
(cd "$prior" && sha256sum --quiet -c "$previous")
mkdir "$out"
for id in D{01..20} Q{12,16}{01..20}; do
    mkdir "$out/$id"
    cp "$prior/$id"/*.{txt,tsv} "$out/$id/"
done
(cd "$out" && sha256sum [DQ]*/*.{tsv,txt} >../part00.sha256)
test "$(wc -l <work/part00.sha256)" = 480
(cd "$prior" && sha256sum --quiet -c ../../../U05-09/work/part00.sha256)
