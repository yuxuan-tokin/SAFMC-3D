"""Reproduce recorded token events and measure the C holding flag between events.
Run from lightweight/ after building its host library. No scan data affect scheduling.
"""
import csv, gzip, json, os, sys
from pathlib import Path
import numpy as np
root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root))
from replay import Radio, BurstRadio, sim

runtime = Path.home()/'miniforge3/envs/cde1302-laptop/Library/bin'
if os.name=='nt' and runtime.is_dir():
    dll_dir=os.add_dll_directory(str(runtime))

class Protocol:
    # Use real token acceptance and verification. Ignore only the scan payload.
    def __init__(self,lib):
        self.peer_accept=lib.peer_accept
        self.peer_verify=lib.peer_verify
        self.peer_sync=lib.peer_sync
    def export_node(self,*args):pass
    def receive(self,*args):return True

def measure(name,seed,mode,libs):
    gazebo=name.startswith('swarm')
    saved=json.loads(gzip.decompress((root/'data'/(name+'.gz')).read_bytes()))
    if gazebo:
        saved=saved[1]
        truth=np.load(root/'data/swarm-input.npz')['truth']
        tracks=np.zeros((3,1800,3))
        for f in range(1080):
            tracks[:,int(f*24/15):int((f+1)*24/15)]=truth[:,f:f+1,:3]
    else:
        tracks=sim.arena(seed)[2]
    r=BurstRadio(libs,tracks,seed) if mode=='burst' else Radio(libs,tracks,seed,mode=='lossy')
    r.tokens=[[0,0,1,1]]
    r.waits=[]
    r.outage=None
    held=[0,0,0,0]
    grants=[0]*3
    parts=[dict(wait=0,transfer=0,payload=0,retries=0) for _ in range(3)]
    phase=['wait']
    deliver=r.deliver
    def classify(i,j,kind):
        phase[0]='transfer' if kind=='token' else 'payload'
        try:
            return (yield from deliver(i,j,kind))
        finally:
            phase[0]='wait'
    r.deliver=classify
    def observe(events):
        prev=None
        for delay in events:
            holders=[i for i,state in enumerate(r.states) if state.holding]
            assert len(holders)<=1
            owner=holders[0] if holders else 3
            if owner!=prev and owner!=3:grants[owner]+=1
            prev=owner
            end=min(r.now+delay,70900)
            held[owner]+=end-r.now
            if owner!=3:
                label=phase[0]
                if label=='payload' and delay==45:label='retries'
                parts[owner][label]+=end-r.now
            yield delay
    r.events=observe(r.events)
    for k in range(48):
        r.advance(1500*k+400,k+1)
    assert r.tokens==saved['events'],name
    assert sum(held)==70900
    for i in range(3):
        lengths=[b[0]-a[0] for a,b in zip(r.tokens,r.tokens[1:]+[[70900]]) if a[1]==i]
        assert sum(parts[i].values())==held[i]
        yield [name,i,len(lengths),sum(lengths),np.median(lengths),grants[i],held[i],held[3],sum(k==i for k,j,_ in r.received),*parts[i].values()]

if __name__=='__main__':
    libs=[Protocol(sim.library(i)) for i in range(3)]
    with open('build/token-timing.csv','w',newline='') as f:
        w=csv.writer(f,lineterminator='\n')
        w.writerow(['session','drone','ring_events','ring_ms','median_ring_ms','holding_intervals','holding_ms','unowned_ms_group','unique_scan_deliveries_sent','turn_wait_ms','token_delivery_ms','payload_success_ms','payload_timeout_ms'])
        for source in ('swarm','17','42','83'):
            for mode in (['reliable','lossy','burst'] if source=='swarm' else ['reliable','lossy']):
                w.writerows(measure(source+'-'+mode,17 if source=='swarm' else int(source),mode,libs))
