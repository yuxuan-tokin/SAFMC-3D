#!/bin/bash
set -eu
cd "$(dirname "$0")"
px=${PX4_HOME:-$HOME/SAFMC-PX4}
seed=${1:-17}
count=${2:-1}
case "$count" in 1|3) ;; *) exit 2;; esac
source "$px/.venv/bin/activate"
mkdir -p build live
python world.py "$px" "$seed"
export GZ_PARTITION=safmc_viewer_$$
export GZ_SIM_RESOURCE_PATH="$px/Tools/simulation/gz/models"
export GZ_SIM_SERVER_CONFIG_PATH="$px/Tools/simulation/gz/server.config"
export PX4_GZ_STANDALONE=1 PX4_SYS_AUTOSTART=4001 PX4_SIM_MODEL=gz_x500 PX4_GZ_WORLD=default HEADLESS=1
pids=()
cleanup(){ for p in "${pids[@]}"; do kill -TERM -- "-$p" 2>/dev/null || true; done; }
trap cleanup EXIT
setsid gz sim -s -r build/arena.sdf >build/gz.log 2>&1 &
pids+=($!)
sleep 3
for ((i=0;i<count;i++)); do
 export PX4_GZ_MODEL_POSE="-1.15,$(python -c "print(-5.2-1.02*$i)"),0.25,0,0,1.5707963"
 setsid "$px/build/px4_sitl_default/bin/px4" -i "$i" -d >"build/px$i.log" 2>&1 &
 pids+=($!)
 sleep 1
done
timeout 300 python -u bridge.py "$seed" "$count"
