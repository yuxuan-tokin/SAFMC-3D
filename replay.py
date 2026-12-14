"""Record virtual sensor measurements once. Each mode runs with new C graphs and radio state."""
from pathlib import Path
import base64, ctypes as C, gzip, hashlib, json, os, sys, random, math
import numpy as np
src=Path(os.getenv('SAFMC_HOME',Path.home()/'SAFMC-core'))
sys.path.insert(0,str(src/'experiments/swarm'))
import simulate as sim
from network import Network
from score import reference,score

MODES = ['independent','reliable','lossy','map-only','map-lossy','px4','burst']

class Radio(Network):
    def turns(self):
        for delay in super().turns():
            if delay>100 and not any(s.holding for s in self.states):
                self.outage=self.now
            yield delay
    def deliver(self,i,j,kind):
        got,ack=yield from super().deliver(i,j,kind)
        if kind=='token' and got:self.tokens.append([self.now,j,self.states[j].generation,self.states[j].round])
        return got,ack
    def send(self,i,j,kind):
        if kind=='token' and i==0 and self.tokens[-1][2]!=self.states[0].generation:
            self.tokens.append([self.now,0,self.states[0].generation,self.states[0].round])
            if self.outage is not None:self.waits.append(self.now-self.outage)
            self.outage=None

        return super().send(i,j,kind)

class BurstRadio(Radio):
    """N2: a shared interference interval in both directions of a pair."""
    def __init__(self,libs,tracks,seed):
        super().__init__(libs,tracks,seed,True)
        # Generate windows independently of packet traffic and retry timing.
        rng=random.Random(seed+8000)
        self.windows=[]
        for i,j in self.pairs:
            if i>=j:continue
            end=0
            while True:
                start=end+max(1,round(rng.expovariate(1/10000)))
                if start>=72000:break
                end=start+rng.randint(100,500)
                self.windows.append([start,end,i,j])
        self.windows.sort()

    def send(self,i,j,kind):
        if not any(a<=self.now<b and x==min(i,j) and y==max(i,j)
                   for a,b,x,y in self.windows):
            return super().send(i,j,kind)
        frame=min(self.now*24//1000,self.tracks.shape[1]-1)
        d=math.dist(self.tracks[i,frame],self.tracks[j,frame])
        band='near' if d<5 else 'mid' if d<10 else 'far'
        lost=self.rng.random()<0.90
        for key in ('total',kind,band,'burst'):
            self.stats[key+'_sent']+=1
            self.stats[key+'_lost']+=int(lost)
        return not lost

def b64(x):return base64.b64encode(x).decode()
def window(track,t):
    # Separate boot-ms histories. Wait at most 60 ms for the next measurement.
    x=np.asarray(track,dtype=np.float64).reshape(-1,5)
    end=np.searchsorted(x[:,0],t/1000+60,side='right')
    return np.ascontiguousarray(x[max(0,end-12):end])

def load_libs(count):
    libs=[sim.library(i) for i in range(count)]
    for lib in libs:
        lib.project.argtypes=[C.c_int]*5+[C.c_void_p]*3+[C.c_int,C.c_void_p,C.c_int]
        lib.project.restype=C.c_int
        lib.raw_origin.argtypes=[C.c_void_p]
    return libs

class Experiment:
    def __init__(self,seed,count,start,mode,radio_seed,libs=None):
        self.seed,self.count,self.start,self.mode=seed,count,start,mode
        self.w,self.p,_=sim.arena(seed)
        self.libs=libs or load_libs(count)
        for i,lib in enumerate(self.libs):
            assert lib.initialize(i)==1436
            lib.enable_peer_icp(int(mode in ('reliable','lossy','burst')))
        self.truth=np.zeros((count,1080,6))
        self.depth=np.empty((count,1081,8,64),np.int16)
        self.status=np.empty(self.depth.shape,'u1')
        self.rays=np.empty((count,1080,8,64),np.int16)
        self.tracks=np.zeros((count,1800,3))
        if mode=='burst':
            self.radio=BurstRadio(self.libs,self.tracks,radio_seed)
        else:
            self.radio=Radio(self.libs,self.tracks,radio_seed,mode in ('lossy','map-lossy')) if mode not in ('independent','px4') else None
        self.cells=bytearray()
        self.run=dict(raw=[],times=[],paths=[],network=[],commits=[],events=[],mode=mode)
        if mode=="burst":self.run["bursts"]=self.radio.windows
        if self.radio:
            self.radio.tokens=self.run['events']
            self.radio.tokens.append([0,0,1,1])
            self.radio.waits=[]
            self.radio.outage=None
        self.rejected=[0]*count
        self.raw=[[] for _ in self.libs]
        self.run["raw"]=self.raw
        self.indices=[]
        self.skips=[]
        self.stats=np.zeros((count,2),'i')
        self.rng=np.random.default_rng(seed)
        self.ts=start+np.rint(np.arange(-1,1080)[:,None]*1e6/15).astype('int64')+np.arange(8)*7000
        self.frames=0

    def tick(self,f,poses,pos,att):
        # Resample actual Gazebo poses at the individual lens capture times.
        for i,lib in enumerate(self.libs):
            x=np.asarray(poses[i][-1800:],float)
            target=self.ts[f+1]/1e6
            if target[-1]>x[-1,0] or target[0]<x[0,0]:raise RuntimeError('Missing Gazebo truth interval')
            for idx in ([0,1] if f==0 else [f+1]):
                times=self.ts[idx]/1e6
                pose=np.array([np.interp(times,x[:,0],x[:,j]) for j in (1,2,4,5,3,6)]).T.copy()
                depth=self.depth[i,idx];v=self.status[i,idx]
                z=np.zeros(64)
                for s in range(8):
                    lib.cast(pose[s].ctypes.data,s,self.w.ctypes.data,len(self.w),self.p.ctypes.data,len(self.p),
                             z.ctypes.data,depth[s].ctypes.data,v[s].ctypes.data)
                if idx:
                    self.truth[i,f]=pose[0,[0,1,4,2,3,5]]
                    self.rays[i,f]=np.where(v==5,depth,-depth)
                depth+=np.rint(self.rng.normal(0,12,depth.shape)).astype('i2')
                v[self.rng.random(depth.shape)<.02]=0
        self.advance(f,pos,att)

    def advance(self,f,pos,att):
        self.frames=f+1
        self.tracks[:,int(f*24/15):int((f+1)*24/15)]=self.truth[:,f:f+1,:3]
        k=len(self.indices)+len(self.skips)
        if k>=48 or f/15<k*1.5+.4:return
        n=len(self.indices)
        r=self.radio
        if r:r.advance(1500*k+400,n)
        for i,lib in enumerate(self.libs):
            for j in range(5):
                t=self.start+k*1500000+j*80000
                p=window(pos[i],t);a=window(att[i],t)
                for s in range(8):
                    idx=np.searchsorted(self.ts[:,s],t,side='right')-1
                    ok=lib.project(n,j,s,int(self.ts[idx,s]),t,self.depth[i,idx,s].ctypes.data,
                                   self.status[i,idx,s].ctypes.data,p.ctypes.data,len(p),a.ctypes.data,len(a))
                    if ok<0:
                        self.skips.append(k)
                        return
                    self.rejected[i]+=int(ok==0)
        if r:
            r.count=n+1
            self.run['network'].append([r.stats['total_sent'],r.stats['total_lost'],len(r.received),r.stats['recoveries']])
        self.indices.append(k)
        paths=[];commits=[]
        for i,lib in enumerate(self.libs):
            xy=np.zeros(2,'f')
            lib.raw_origin(xy.ctypes.data)
            self.raw[i].append(xy.tolist())
            assert lib.add_node(n)==n
            commits.append(bool(self.mode!='px4' and ((n+1)%5==0 or k==47) and lib.solve(n+1,k==47,self.stats[i].ctypes.data)))
            record=C.create_string_buffer(1436)
            path=[]
            for j in range(n+1):
                lib.export_node(j,record)
                path.append(np.frombuffer(record,'f',2).tolist())
            paths.append(path)
            own=sim.grid(lib,n+1,False)
            grid=sim.grid(lib,n+1,True)
            if grid.max()>2:raise ValueError('unexpected grid state')
            self.final_grid=getattr(self,'final_grid',{})
            self.final_grid[i]=grid.copy()
            grid[(own==0)&(grid>0)]+=2
            self.cells.extend(grid.tobytes())
        self.run['paths'].append(paths);self.run['commits'].append(commits);self.run['times'].append(k*1.5+.4)

    def save(self,path):
        d=dict(hz=15,walls=self.w.tolist(),pillars=self.p.tolist(),poses=self.truth[:,:self.frames].round(6).tolist(),
               rays=[b64(x[:self.frames]) for x in self.rays])
        data=json.dumps([d,dict(self.run,cells=b64(self.cells))],separators=(',',':')).encode()
        tmp=path.with_suffix('.tmp')
        tmp.write_bytes(gzip.compress(data,compresslevel=1,mtime=0))
        tmp.replace(path)

    def save_raw(self,pos,att):
        streams={f'{k}{i}':np.array(seq) for k,seqs in [('p',pos),('a',att)] for i,seq in enumerate(seqs)}
        np.savez_compressed('live/raw.npz',seed=self.seed,start=self.start,truth=self.truth,ts=self.ts,
                            depth=self.depth,status=self.status,rays=self.rays,**streams)

    def metrics(self):
        ref=reference(self.w,self.p)
        rows=[]
        for i in range(self.count):
            truth=np.array([np.interp(np.array(self.indices)*22.5,np.arange(1080),v) for v in self.truth[i,:,:2].T]).T
            def rmse(x):return float(np.sqrt(np.mean(np.sum((x-truth)**2,axis=1))))
            rows.append(dict(px4_rmse_m=rmse(self.raw[i]),slam_rmse_m=rmse(self.run['paths'][-1][i]),
                             peer_constraints=int(self.stats[i,0]),local_loops=int(self.stats[i,1]),
                             **score(self.final_grid[i],ref)))
        r=self.radio
        return dict(drones=rows,skipped_slots=self.skips,rejected_sensor_frames=self.rejected,
                    network=dict(r.stats,unique_scans_received=len(r.received),
                                 eligible_deliveries=6*max(0,len(self.indices)-1),
                                 recovery_gaps_ms=r.waits) if r else {})

if __name__=='__main__':
    raw=Path(sys.argv[1])
    output=Path('live')
    output.mkdir(exist_ok=True)
    a=dict(np.load(raw))
    count=len(a['truth'])
    libs=load_libs(count)
    pos=[a['p'+str(i)] for i in range(count)]
    att=[a['a'+str(i)] for i in range(count)]
    report={'input_sha256':hashlib.sha256(raw.read_bytes()).hexdigest(),'seed':int(a['seed'])}
    for mode in (MODES if count==3 else ['independent']):
        e=Experiment(int(a['seed']),count,int(a['start']),mode,int(a['seed']),libs)
        for field in ['truth','ts','depth','status','rays']:setattr(e,field,a[field])
        for f in range(1080):e.advance(f,pos,att)
        e.save(Path('live/'+mode+'.gz'))
        report[mode]=e.metrics()
        if mode=='independent':
            baseline=(e.raw,e.indices,e.rejected)
        else:
            assert baseline==(e.raw,e.indices,e.rejected), 'Input mismatch between modes'
    Path('live/results.json').write_text(json.dumps(report,indent=2)+'\n')
