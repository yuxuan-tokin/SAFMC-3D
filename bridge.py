"""Local Gazebo pose stream + PX4 SITL telemetry. Use only with launch.sh."""
import sys, time, os, math, threading
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from pymavlink import mavutil as mav
from gz.transport13 import Node
from gz.msgs10.pose_v_pb2 import Pose_V
src=Path(os.getenv('SAFMC_HOME',Path.home()/'SAFMC-core'))
sys.path.insert(0,str(src/'experiments/swarm'))
import simulate as sim

seed,count=map(int,sys.argv[1:])

links=[mav.mavlink_connection('udpin:127.0.0.1:'+str(14540+i),source_system=230+i) for i in range(count)]
latest={}
poses_log=[[] for _ in links]
pos=[[] for _ in links]
att=[[] for _ in links]
def poses(msg):
    stamp=msg.header.stamp
    for p in msg.pose:
        if p.name.startswith('x500_') and p.name[5:].isdigit():
            q=p.orientation
            r,b,y=Rotation.from_quat([q.x,q.y,q.z,q.w]).as_euler('xyz')
            i=int(p.name[5:])
            if i>=count: continue
            offset=Rotation.from_quat([q.x,q.y,q.z,q.w]).apply([0.,0.,.24])
            latest[i]=(stamp.sec+stamp.nsec*1e-9,[p.position.y+offset[1],p.position.x+offset[0],p.position.z+offset[2],r,-b,math.pi/2-y])
            poses_log[i].append([latest[i][0],*latest[i][1]])
node=Node()
assert node.subscribe(Pose_V,'/world/default/pose/info',poses)
def command(i,cmd,*args):
    link=links[i]
    link.mav.command_long_send(i+1,1,cmd,0,*(list(args)+[0.]*(7-len(args))))
def target(i,point):
    links[i].mav.set_position_target_local_ned_send(0,i+1,1,1,0b100111111000,
        float(point[0]+5.2+1.02*i),float(point[1]+1.15),-1,0,0,0,0,0,0,0,0)
def point(i,t): return sim.route(i,np.array([max(0,t)]))[0]
def telemetry():
    for i,l in enumerate(links):
        while (msg:=l.recv_match(blocking=False)) is not None:
            if msg.get_type()=='LOCAL_POSITION_NED':
                pos[i].append([msg.time_boot_ms,msg.x-5.2-1.02*i,msg.y-1.15,0,0])
            if msg.get_type()=='ATTITUDE_QUATERNION':
                att[i].append([msg.time_boot_ms,msg.q1,msg.q2,msg.q3,msg.q4])
def ready():
    return all(i in latest and all(k in l.messages for k in ('LOCAL_POSITION_NED','ATTITUDE','HEARTBEAT')) for i,l in enumerate(links))
start=time.monotonic()
while not ready():
    telemetry()
    if time.monotonic()-start>45: raise RuntimeError(('Missing telemetry',list(latest),[list(l.messages) for l in links]))
    time.sleep(.02)
print('Gazebo and PX4 telemetry connected')
stop=threading.Event()
def clock():return min(latest[i][0] for i in range(count))
launch=clock()
print('Clocks',launch,[p[-1][0]/1000 for p in pos])
def control():
    last=-1
    while not stop.is_set():
        telemetry()
        elapsed=clock()-launch
        for i,l in enumerate(links):
            target(i,point(i,elapsed-14))
            if int(elapsed)!=last:
                l.mav.heartbeat_send(6,8,0,0,0)
                for msg in [31,32]: command(i,511,msg,66667)
                if 6<=elapsed<14 and not l.motors_armed():
                    command(i,176,1,6)
                    if elapsed>=7:command(i,400,1)
        last=int(elapsed)
        time.sleep(.020)
threading.Thread(target=control,daemon=True).start()
while clock()-launch<14: time.sleep(.02)
print('Start altitudes',[latest[i][1][2] for i in range(count)])
if min(latest[i][1][2] for i in range(count))<.45:raise RuntimeError('SITL takeoff failed. Check build/px*.log')

from replay import Experiment
start_us=round((launch+14)*1e6)
exp=Experiment(seed,count,start_us,'lossy' if count==3 else 'independent',seed)
for f in range(1080):
    while clock()-launch<14+f/15+.10:time.sleep(.003)
    exp.tick(f,poses_log,pos,att)
    if f%150==0:exp.save(Path('live/session.gz'))
exp.save(Path('live/session.gz'))
exp.save_raw(pos,att)
print('Saved simulation inputs',exp.rejected)
stop.set()
