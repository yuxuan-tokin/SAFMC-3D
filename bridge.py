"""Local Gazebo pose stream + PX4 SITL telemetry. Use only with launch.sh."""
import sys, time, os, gzip, json, base64, math, threading
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from pymavlink import mavutil as mav
from gz.transport13 import Node
from gz.msgs10.pose_v_pb2 import Pose_V
src=Path(os.getenv('SAFMC_HOME',Path.home()/'SAFMC-core'))
sys.path.insert(0,str(src/'experiments/swarm'))
import simulate as sim
from network import Network
seed,count=map(int,sys.argv[1:])
walls,pillars,_=sim.arena(seed)
libs=[sim.library(i) for i in range(count)]
for i,lib in enumerate(libs): assert lib.initialize(i)==1436
links=[mav.mavlink_connection('udpin:127.0.0.1:'+str(14540+i),source_system=230+i) for i in range(count)]
latest={}
def poses(msg):
    stamp=msg.header.stamp
    for p in msg.pose:
        if p.name.startswith('x500_') and p.name[5:].isdigit():
            q=p.orientation
            r,b,y=Rotation.from_quat([q.x,q.y,q.z,q.w]).as_euler('xyz')
            latest[int(p.name[5:])]=(stamp.sec+stamp.nsec*1e-9,[p.position.y,p.position.x,p.position.z,r,-b,math.pi/2-y])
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
        while l.recv_match(blocking=False): pass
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
def control():
    last=-1
    while not stop.is_set():
        telemetry()
        elapsed=clock()-launch
        for i,l in enumerate(links):
            target(i,point(i,elapsed-14))
            if int(elapsed)!=last:
                l.mav.heartbeat_send(6,8,0,0,0)
                for msg in [30,32]: command(i,511,msg,33333)
                if 6<=elapsed<14 and not l.motors_armed():
                    command(i,176,1,6)
                    if elapsed>=7:command(i,400,1)
        last=int(elapsed)
        time.sleep(.035)
threading.Thread(target=control,daemon=True).start()
while clock()-launch<14: time.sleep(.02)
print('Start altitudes',[latest[i][1][2] for i in range(count)])
if min(latest[i][1][2] for i in range(count))<.45:raise RuntimeError('SITL takeoff failed. Check build/px*.log')
truth=[[] for _ in libs]; rays=[bytearray() for _ in libs]
history=[[] for _ in libs]
tracks=np.zeros((count,1800,2))
events=[[0,0,1,1]] if count==3 else []
class Radio(Network):
    def deliver(self,i,j,kind):
        got,ack=yield from super().deliver(i,j,kind)
        if kind=='token' and got:events.append([self.now,j,self.states[j].generation,self.states[j].round])
        return got,ack
    def send(self,i,j,kind):
        if kind=='token' and i==0 and events[-1][2]!=self.states[0].generation:
            events.append([self.now,0,self.states[0].generation,self.states[0].round])
        return super().send(i,j,kind)
radio=Radio(libs,tracks,seed,True) if count==3 else None
rng=np.random.default_rng(seed)
cells=bytearray()
run=dict(times=[],paths=[],network=[],commits=[],events=events)
def b64(x):return base64.b64encode(x).decode()
def save():
    d=dict(hz=15,walls=walls.tolist(),pillars=pillars.tolist(),poses=truth,rays=list(map(b64,rays)))
    data=json.dumps([d,dict(run,cells=b64(cells))],separators=(',',':')).encode()
    tmp=Path('live/session.tmp')
    tmp.write_bytes(gzip.compress(data,compresslevel=1))
    tmp.replace('live/session.gz')
def capture(i,x):
    lib=libs[i]
    pose=np.array([x[0],x[1],x[3],x[4],x[2],x[5]],float)
    depth=np.empty((8,64),np.int16); status=np.empty_like(depth,np.uint8)
    noise=np.zeros(64)
    for s in range(8):
        lib.cast(pose.ctypes.data,s,walls.ctypes.data,len(walls),pillars.ctypes.data,len(pillars),
                 noise.ctypes.data,depth[s].ctypes.data,status[s].ctypes.data)
    rays[i].extend(np.where(status==5,depth,-depth).astype('<i2').tobytes())
    depth+=np.rint(rng.normal(0,12,depth.shape)).astype('i2')
    status[rng.random(depth.shape)<.02]=0
    m=links[i].messages
    a=m['ATTITUDE'];p=m['LOCAL_POSITION_NED']
    q=Rotation.from_euler('xyz',[a.roll,a.pitch,a.yaw]).as_quat()
    px=np.array([p.x-5.2-1.02*i,p.y-1.15,q[3],*q[:3]],'f')
    history[i].append((depth,status,px))
def graph(k):
    if radio:
        radio.advance(1500*k+400,k+1)
        run['network'].append([radio.stats['total_sent'],radio.stats['total_lost'],len(radio.received),radio.stats['recoveries']])
    paths=[];commits=[]
    for i,lib in enumerate(libs):
        for f in range(5):
            index=round((k*1.5+f*.08)*15)
            d,v,px=history[i][index]
            ms=np.arange(4,dtype='i')*50+1000
            samples=np.tile(px,(4,1))
            for s in range(8):
                lib.project(k,f,s,1050000,1050000,d[s].ctypes.data,v[s].ctypes.data,ms.ctypes.data,samples.ctypes.data)
        assert lib.add_node(k)==k
        stats=np.zeros(2,'i')
        commits.append(bool(((k+1)%5==0 or k==47) and lib.solve(k+1,k==47,stats.ctypes.data)))
        record=sim.C.create_string_buffer(1436)
        path=[]
        for j in range(k+1):
            lib.export_node(j,record)
            path.append(np.frombuffer(record,'f',2).tolist())
        paths.append(path)
        own=sim.grid(lib,k+1,False)
        grid=sim.grid(lib,k+1,True)
        grid[(own==0)&(grid>0)]+=2
        cells.extend(grid.tobytes())
    run['paths'].append(paths);run['commits'].append(commits);run['times'].append(k*1.5+.4)
for f in range(1080):
    while clock()-launch<14+f/15:time.sleep(.003)
    for i in range(count):
        x=latest[i][1]
        truth[i].append(x)
        tracks[i,int(f*24/15):int((f+1)*24/15)]=x[:2]
        capture(i,x)
    k=len(run['times'])
    if k<48 and f/15>=k*1.5+.4:graph(k)
    if f%15==0:save()
save()
stop.set()
print('Finished',len(run['times']),'graph nodes')
