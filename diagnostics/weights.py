"""Replay a recorded solo or swarm flight with four host-only yaw weight pairs."""
import csv
import ctypes as C
from pathlib import Path
import sys
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from replay import Experiment, load_libs

class Weights(C.Structure):
    _fields_ = [(name,C.c_float) for name in ('xy','yaw','icp_xy','icp_yaw')]

def sweep(source, output):
    with np.load(source) as recording:
        a = dict(recording)
    n = len(a['truth'])
    seed = int(a['seed'])
    libs = load_libs(n)
    pos = [a[f'p{i}'] for i in range(n)]
    att = [a[f'a{i}'] for i in range(n)]
    with open(output, 'w', newline='') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['odom_yaw_sigma_deg','icp_yaw_sigma_deg','mode','drone',
                         'trajectory_cm','surface_cm','loops','peer'])
        for yaw,icp in [(.001745,.05236),(.005236,.05236),(.001745,.008727),(.005236,.008727)]:
            for mode in (['independent','reliable'] if n==3 else ['independent']):
                exp = Experiment(seed,n,int(a['start']),mode,seed,libs)
                for lib in libs:
                    lib.slam_set_weights(C.byref(Weights(.08,yaw,.03,icp)))
                for field in ('truth','ts','depth','status','rays'):
                    setattr(exp,field,a[field])
                for frame in range(1080):
                    exp.advance(frame,pos,att)
                for i,row in enumerate(exp.metrics()['drones']):
                    writer.writerow([round(np.degrees(yaw),2),round(np.degrees(icp),2),mode,i,
                                     round(100*row['slam_rmse_m'],2),round(100*row['occupied_surface_rmse_m'],2),
                                     row['local_loops'],row['peer_constraints']])

if __name__=='__main__':
    sweep(*sys.argv[1:])
