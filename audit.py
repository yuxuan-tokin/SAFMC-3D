"""Require flight evidence of indoor aiding from every PX4 process."""
from pathlib import Path
import sys,json
import numpy as np
from pyulog import ULog
out=[]
root=Path(sys.argv[1])/'build/px4_sitl_default/rootfs'
start=int(np.load('live/raw.npz')['start'])
for i in range(int(sys.argv[2])):
    base=root/str(i)/'log'
    file=max(base.rglob('*.ulg'),key=lambda p:p.stat().st_mtime)
    log=ULog(str(file),message_name_filter_list=['estimator_status_flags','sensor_gyro','vehicle_imu_status','vehicle_land_detected'])
    params=log.initial_parameters
    keys=['EKF2_GPS_CTRL','EKF2_EV_CTRL','EKF2_MAG_TYPE','EKF2_BARO_CTRL','EKF2_OF_CTRL','EKF2_RNG_CTRL','EKF2_HGT_REF']
    vals=[params.get(k) for k in keys]
    print(file.name,vals)
    assert vals==[0,0,5,0,1,2,2],vals
    data=log.get_dataset('estimator_status_flags').data
    mask=(data['timestamp']>=start)&(data['timestamp']<=start+72000000)
    fields=['cs_opt_flow','cs_rng_hgt','cs_gps','cs_gps_hgt','cs_gps_yaw','cs_ev_pos','cs_ev_vel','cs_ev_hgt','cs_ev_yaw','cs_mag_hdg','cs_mag_3d','cs_baro_hgt']
    flags={k:int(data[k][mask].sum()) for k in fields}
    print(flags)
    assert mask.sum()>10 and flags['cs_opt_flow'] and flags['cs_rng_hgt']
    assert data['timestamp'][mask][0] <= start+2000000
    assert data['timestamp'][mask][-1] >= start+70000000
    assert not any(flags[k] for k in fields[2:])
    out.append(dict(drone=i,status_samples=int(mask.sum()),active=flags,params={k:params[k] for k in keys+['MC_ROLL_P','MC_PITCH_P','MC_YAW_P','MPC_XY_P','MPC_TILTMAX_AIR']}))
Path('live/audit.json').write_text(json.dumps(out,indent=2)+'\n')
