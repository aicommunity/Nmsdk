set -euo pipefail
base=/home/user/timelearner-refactor
out="$base/readbacks/s10-artifact-publication-elder-a1"
trap 'echo $? > "$out/process-exit-status.txt"' EXIT
mkdir "$out/source"
git -C "$base/source-order-fixed-a1" -c fetch.recurseSubmodules=false fetch https://github.com/aicommunity/Nmsdk.git 1113fd0fe6c87d04dd2bd182d63067e7a16ffd08 > "$out/fetch.log" 2>&1
git -C "$base/source-order-fixed-a1" archive 1113fd0fe6c87d04dd2bd182d63067e7a16ffd08 Scripts | tar -x -C "$out/source"
cd "$out/source"
export PYTHONDONTWRITEBYTECODE=1
python3 -m unittest Scripts.StructTrain.TimeLearner.tests.test_publisher -v > "$out/tests.log" 2>&1

