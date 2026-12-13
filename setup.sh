#!/bin/bash
# Ubuntu 24.04 with Gazebo Harmonic development packages and PX4 build prerequisites.
set -eu
cd "$(dirname "$0")"
px=${PX4_HOME:-$HOME/SAFMC-PX4}
core=${SAFMC_HOME:-$HOME/SAFMC-core}
if [ ! -d "$core" ]; then
 git clone https://github.com/yuxuan-tokin/SAFMC_SWARM_SLAM.git "$core"
 git -C "$core" checkout --detach 71f47ad395a135da9c45518c968b06211f3b54af
fi
if [ ! -d "$px" ]; then
 git clone --depth=1 -b v1.16.0 https://github.com/PX4/PX4-Autopilot.git "$px"
fi
if [ ! -e "$px/.venv/bin/activate" ]; then python3 -m venv --system-site-packages "$px/.venv"; fi
source "$px/.venv/bin/activate"
pip install kconfiglib empy==3.3.4 pyros-genmsg jinja2 jsonschema packaging pymavlink pyyaml toml setuptools numpy scipy sympy pyserial ninja
python -c 'from gz.transport13 import Node; from gz.msgs10.pose_v_pb2 import Pose_V'
if [ ! -x "$px/build/px4_sitl_default/bin/px4" ]; then
 cmake -S "$px" -B "$px/build/px4_sitl_default" -G Ninja -DCONFIG=px4_sitl_default
 ninja -C "$px/build/px4_sitl_default" -j3 px4
fi
python build_host.py
