#!/bin/bash
# Ubuntu 24.04 with Gazebo Harmonic development packages and PX4 build prerequisites.
set -eu
cd "$(dirname "$0")"
px=${PX4_HOME:-$HOME/SAFMC-115}
core=${SAFMC_HOME:-$HOME/SAFMC-core}
rev=$(cat firmware-revision.txt)
if [ ! -d "$core" ]; then
 git clone https://github.com/yuxuan-tokin/SAFMC_SWARM_SLAM.git "$core"
 git -C "$core" checkout --detach "$rev"
fi
if [ "$(git -C "$core" rev-parse HEAD)" != "$rev" ]; then
 echo "Select a clean SAFMC_HOME checkout at $rev. Existing checkout left unchanged." >&2
 exit 1
fi
if [ ! -d "$px" ]; then
 git clone --depth=1 -b v1.15.4 https://github.com/PX4/PX4-Autopilot.git "$px"
fi
env_dir=${SAFMC_ENV:-$px/.venv}
if [ ! -e "$env_dir/bin/activate" ]; then python3 -m venv --system-site-packages "$env_dir"; fi
source "$env_dir/bin/activate"
pip install future pyulog kconfiglib empy==3.3.4 pyros-genmsg jinja2 jsonschema packaging pymavlink pyyaml toml setuptools numpy scipy sympy pyserial ninja
python -c 'from gz.transport13 import Node; from gz.msgs10.pose_v_pb2 import Pose_V'
python patch_px4.py "$px"
if [ ! -e "$px/build/px4_sitl_default/build.ninja" ]; then
 cmake -S "$px" -B "$px/build/px4_sitl_default" -G Ninja -DCONFIG=px4_sitl_default
fi
ninja -C "$px/build/px4_sitl_default" -j3 px4
python build_host.py
