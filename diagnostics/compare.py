from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from replay import Experiment,load_libs,np,C
from scipy.spatial.transform import Rotation
import csv
class W(C.Structure):
    _fields_=[(x,C.c_float) for x in ('xy','yaw','ix','iy')]
a=dict(np.load(sys.argv[1]))
libs=load_libs(3)
with open(sys.argv[2],'w') as f:
 w=csv.writer(f)
 w.writerow(['input','drone','raw_cm','slam_cm','surface_cm','loops'])
 for case in ['baseline','weights D','ideal motion','ideal ToF','both ideal']:
    e=Experiment(17,3,int(a['start']),'independent',17,libs)
    for field in ['truth','ts','depth','status','rays']:setattr(e,field,a[field].copy())
    pos=[];att=[]
    for i,l in enumerate(libs):
        l.slam_set_weights(C.byref(W(.08,.005236,.03,.008727) if case=='weights D' else W(.08,.001745,.03,.05236)))
        p=a['p'+str(i)].copy();q=a['a'+str(i)].copy()
        if case in ('ideal motion','both ideal'):
            def interp(t,j):return np.interp((t-int(a['start'])/1000)*.015,np.arange(1080),e.truth[i,:,j])
            for j in (0,1):p[:,j+1]=interp(p[:,0],j)
            q[:,1:]=Rotation.from_euler('xyz',np.stack([interp(q[:,0],j) for j in (3,4,5)],axis=1)).as_quat()[:,[3,0,1,2]]
        pos.append(p);att.append(q)
    if case in ('ideal ToF','both ideal'):
        e.depth[:,1:]=abs(e.rays)
        e.status[:,1:]=np.where(e.rays>0,5,255)
    for t in range(1080):e.advance(t,pos,att)
    for i,r in enumerate(e.metrics()['drones']):
        w.writerow([case,i,*[round(r[k]*100,3) for k in ('px4_rmse_m','slam_rmse_m','occupied_surface_rmse_m')],r['local_loops']])
    f.flush()
