from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from replay import Experiment,load_libs,np,C
from scipy.spatial.transform import Rotation
import csv
a=dict(np.load(sys.argv[1]))
libs=load_libs(3)
with open(sys.argv[2],"w") as f:
 w=csv.writer(f)
 w.writerow(['depth','drone','endpoints','median_cm','p95_cm','rms_cm','over10_pct'])
 for case in ['clean','noisy']:
    e=Experiment(17,3,int(a['start']),'px4',17,libs)
    for field in ['truth','ts','depth','status','rays']:setattr(e,field,a[field].copy())
    pos=[];att=[]
    for i,l in enumerate(libs):
        p=a['p'+str(i)].copy();q=a['a'+str(i)].copy()
        def interp(t,j):return np.interp((t-int(a['start'])/1000)*.015,np.arange(1080),e.truth[i,:,j])
        for j in (0,1):p[:,j+1]=interp(p[:,0],j)
        q[:,1:]=Rotation.from_euler('xyz',np.stack([interp(q[:,0],j) for j in (3,4,5)],axis=1)).as_quat()[:,[3,0,1,2]]
        pos.append(p);att.append(q)
    if case=='clean':
        e.depth[:,1:]=abs(e.rays)
        e.status[:,1:]=np.where(e.rays>0,5,255)
    for t in range(1080):e.advance(t,pos,att)
    for i,l in enumerate(libs):
        cloud=[]
        for k in range(48):
            buf=C.create_string_buffer(1436);l.export_node(k,buf)
            x,y,yaw=np.frombuffer(buf,'f',3)
            for j in range(5):
                off=16+j*284
                xy=np.frombuffer(buf,'i2',128,off).reshape(-1,2)
                xy=xy[abs(xy[:,0].astype(float))<32767]/1000
                dx,dy,b=np.frombuffer(buf,'f',3,off+272)
                def rot(a):return np.array([[np.cos(a),np.sin(a)],[-np.sin(a),np.cos(a)]])
                cloud.extend(xy@rot(yaw+b)+np.array([dx,dy])@rot(yaw)+[x,y])
        x,y=np.array(cloud).T
        err=[]
        for lo,hi,left,right,h in e.w:
            dx=abs(x-(lo+hi)/2)-(hi-lo)/2;dy=abs(y-(left+right)/2)-(right-left)/2
            err.append(abs(np.hypot(dx.clip(0),dy.clip(0))+np.minimum(np.maximum(dx,dy),0)))
        for n,v in e.p:err.append(abs(np.hypot(x-n,y-v)-.15))
        z=np.min(err,axis=0)*100
        w.writerow([case,i,len(z),*np.percentile(z,[50,95]),np.sqrt(np.mean(z*z)),100*np.mean(z>10)])
