"""Run the pinned simulator in an isolated build directory and export viewer frames."""
import sys, os, gzip, json, base64, shutil, ctypes as C
from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent
src=root/'lightweight'
sys.path.insert(0,str(src))
import simulate as sim
from network import Network
out=root/'data'
out.mkdir(exist_ok=True)
(root/'build/build').mkdir(parents=True,exist_ok=True)
os.chdir(root/'build')
shutil.copyfile(src/'build/host.dll','build/host.dll')
runtime=os.add_dll_directory(str(Path.home()/'miniforge3/envs/cde1302-laptop/Library/bin')) if os.name=='nt' and (Path.home()/'miniforge3/envs/cde1302-laptop/Library/bin').is_dir() else None
libs=[sim.library(i) for i in range(3)]
sim.networks={}
class Log(Network):
    def deliver(self,i,j,kind):
        got,ack=yield from super().deliver(i,j,kind)
        if kind=='token' and got:
            events.append([self.now,j,self.states[j].generation,self.states[j].round])
        return got,ack
    def send(self,i,j,kind):
        if kind=='token' and i==0 and events[-1][2]!=self.states[0].generation:
            events.append([self.now,0,self.states[0].generation,self.states[0].round])
        return super().send(i,j,kind)
sim.Network=Log
def b64(a): return base64.b64encode(a.tobytes()).decode()
def dump(name,d):
    (out/(name+'.gz')).write_bytes(gzip.compress(json.dumps(d,separators=(',',':')).encode(),compresslevel=5,mtime=0))
for seed in (17,42,83):
    room=sim.arena(seed)
    w,p,_=room
    inputs=[sim.measurements(lib,seed,i,*room[:2]) for i,lib in enumerate(libs)]
    poses=[]; rays=[]
    for i,lib in enumerate(libs):
        samples=sim.state(i,np.arange(1080)/15)
        poses.append(np.column_stack([samples[:,:2],np.ones(len(samples)),samples[:,2:],np.zeros(len(samples))]).round(6).tolist())
        d=np.zeros((1080,8,64),np.int16)
        v=np.empty(64,np.uint8)
        noise=np.zeros(64)
        for f,x in enumerate(samples):
            for s in range(8):
                lib.cast(x.ctypes.data,s,w.ctypes.data,len(w),p.ctypes.data,len(p),noise.ctypes.data,d[f,s].ctypes.data,v.ctypes.data)
                d[f,s,v!=5]*=-1
        rays.append(b64(d))
    dump(str(seed),dict(walls=w.tolist(),pillars=p.tolist(),poses=poses,rays=rays,hz=15))
    for mode in ('independent','reliable','lossy'):
        events=[[0,0,1,1]] if mode!='independent' else []
        rows=list(sim.trial(seed,libs,inputs,room,mode))
        a=np.load(f'build/{seed}-{mode}.npz')
        cells=a['maps'].copy()
        cells[(a['own']==0)&(cells>0)]+=2
        dump(f'{seed}-{mode}',dict(events=events,cells=b64(cells),paths=a['estimates'].round(5).tolist(),
            commits=a['commits'].tolist(),network=a['network'].tolist(),metrics=rows,times=(a['times']+.4).tolist()))
        print(seed,mode,flush=True)
