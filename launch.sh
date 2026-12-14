#!/bin/bash
set -eu
cd "$(dirname "$0")"
px=${PX4_HOME:-$HOME/SAFMC-115}
seed=${1:-17}
count=${2:-1}
case "$count" in 1|3) ;; *) exit 2;; esac
env_dir=${SAFMC_ENV:-$px/.venv}
source "$env_dir/bin/activate"
grep -q "SAFMC indoor simulation" "$px/ROMFS/px4fmu_common/init.d-posix/airframes/4001_gz_x500" || exit 1
mkdir -p build live
python world.py "$px" "$seed"
export GZ_PARTITION=safmc_viewer_$$
export GZ_SIM_RESOURCE_PATH="$px/Tools/simulation/gz/models"

export PX4_GZ_STANDALONE=1 PX4_SYS_AUTOSTART=4001 PX4_SIM_MODEL=gz_x500 PX4_GZ_WORLD=default HEADLESS=1
pids=()
cleanup(){ for p in "${pids[@]}"; do kill -TERM -- "-$p" 2>/dev/null || true; done; }
trap cleanup EXIT
setsid gz sim -s -r build/arena.sdf >build/gz.log 2>&1 &
pids+=($!)
sleep 3
for ((i=0;i<count;i++)); do
 export SAFMC_SEED=$((seed*10+i))
 export PX4_GZ_MODEL_POSE="-1.15,$(python -c "print(-5.2-1.02*$i)"),0.25,0,0,1.5707963"
 setsid "$px/build/px4_sitl_default/bin/px4" -i "$i" -d >"build/px$i.log" 2>&1 &
 pids+=($!)
 sleep 1
done
timeout 360 python -u bridge.py "$seed" "$count"
cleanup
trap - EXIT
sleep 2
python audit.py "$px" "$count"
python replay.py live/raw.npz
