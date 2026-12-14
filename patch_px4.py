"""Patch only the dedicated v1.15.4 simulator checkout. Repeated builds are idempotent."""
from pathlib import Path
import sys, subprocess
px=Path(sys.argv[1])
assert subprocess.check_output(['git','-C',px,'rev-parse','HEAD'],text=True).strip()=='99c40407ffd7ac184e2d7b4b293f36f10fe561ef'
def apply(path,changes):
    file=px/path
    original=subprocess.check_output(['git','-C',px,'show','HEAD:'+path],text=True)
    s=original
    for a,b in changes:
        assert s.count(a)==1,a
        s=s.replace(a,b)
    existing=file.read_text()
    if existing!=s:
        if existing!=original and 'SAFMC indoor simulation' not in existing:
            raise RuntimeError('Unrelated changes in '+path)
        file.write_text(s)
apply('src/modules/simulation/gz_bridge/GZBridge.cpp',[
('#include "GZBridge.hpp"','''// SAFMC indoor simulation
#include <random>
#include "GZBridge.hpp"
#include <uORB/topics/sensor_optical_flow.h>
#include <uORB/topics/distance_sensor.h>'''),
('sensor_accel.temperature = NAN;', '''static const uint64_t started = time_us;
    const float age = (time_us-started)*1.e-6f;
    const float warm = 1.f-expf(-age/60.f);
    const float temp = 25.f+10.f*warm;
    sensor_accel.temperature = temp;
    sensor_accel.x += 0.002f;'''),
('sensor_gyro.temperature = NAN;', '''sensor_gyro.temperature = temp;
    static const float rate = getenv("SAFMC_THERMAL_DPS") ? strtof(getenv("SAFMC_THERMAL_DPS"),nullptr) : 0.1f;
    sensor_gyro.z += 0.01745329252f * (0.01f + rate*warm);'''),
('_position_prev = position;',Path('indoor.inc').read_text()+'\n            _position_prev = position;'),
('_visual_odometry_pub.publish(odom);','(void)odom; // no external odometry')])
settings="""SENS_EN_GPSSIM 0
SENS_EN_MAGSIM 0
SYS_HAS_MAG 0
EKF2_MAG_TYPE 5
EKF2_GPS_CTRL 0
EKF2_EV_CTRL 0
EKF2_BARO_CTRL 0
EKF2_OF_CTRL 1
EKF2_OF_DELAY 20
EKF2_RNG_CTRL 2
EKF2_HGT_REF 2
EKF2_RNG_DELAY 5
EKF2_RNG_NOISE 0.02
SENS_FLOW_ROT 0
SENS_FLOW_MINHGT 0.03
MC_ROLL_P 6.5
MC_PITCH_P 6.5
MC_YAW_P 2.8
MPC_XY_P 0.95
MPC_XY_VEL_P_ACC 1.8
MPC_XY_VEL_I_ACC 0.4
MPC_XY_VEL_D_ACC 0.2
MPC_TILTMAX_AIR 45
MPC_ACC_HOR 3
MPC_ACC_HOR_MAX 5
MPC_JERK_MAX 8
MPC_JERK_AUTO 4"""
anchor='param set-default SENS_EN_MAGSIM 1'
apply('ROMFS/px4fmu_common/init.d-posix/airframes/4001_gz_x500',[(anchor,'# SAFMC indoor simulation\n'+'\n'.join('param set '+x for x in settings.splitlines())),('param set-default SENS_EN_GPSSIM 1','# No satellite receiver')])
