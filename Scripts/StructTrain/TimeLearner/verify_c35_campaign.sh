#!/bin/bash
set -euo pipefail
where=$(mktemp -d)
echo "Summary reconstruction in $where"
g++ -std=c++17 -O3 -fopenmp -I C35/fit C35/fit/replay_c18_axon.cpp -o "$where/replay_c18_axon"
python3 -B -m C35.report_source.campaign_c35 . "$where" > "$where/campaign.json"
for f in campaign.json outcomes.csv choices.csv paired.csv whole_cost.json whole_cost.csv first_attempts.json first_attempts.csv; do
    cmp "$where/$f" "C35/$f"
done
python3 -B -m unittest $(ls C35/report_source/tests/test*.py | sed 's@/@.@g;s/\.py$//')
echo 'C35, first attempts and matched outcomes verified'
