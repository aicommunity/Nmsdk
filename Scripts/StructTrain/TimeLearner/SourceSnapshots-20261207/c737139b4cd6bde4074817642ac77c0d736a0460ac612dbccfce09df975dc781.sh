export NMSDK=$HOME/tl-agent/Nmsdk
export PLAN=$NMSDK/Docs/Audit/TimeLearner-2026-09-26-review/plans/AGENT_PLAN_2026-10-20
export TOOLS=$PLAN/tools
export CABLE=$TOOLS/cable_model
export ST=$NMSDK/Bin/Configs/SpikeSamples/StructTrain
export DATA=/media/user/Data/TLAgent-20261020
export TIMELEARNER_MATRIX_RUNS_ROOT=$DATA/runs
export REPORTS=$DATA/agent-reports
export HOSTTAG=17
mkid() { echo "$1-$HOSTTAG-$(date -u +%Y%m%dT%H%MZ)-$RANDOM"; }
A0_CONSOLE_SHA256=5afd8158f0cebde83c5e3a350660fe9689f790a6a2706f4825bcd5864081e78c
export LD_LIBRARY_PATH="$HOME/tl-agent/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

# DEBT-17: prefer Elder-matched glog 0.4 (see lib/README_glog_pin.txt)
