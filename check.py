"""Validate binary dimensions, time ordering and simulation output."""
from pathlib import Path
import gzip, json, base64, math
def read(f):return json.loads(gzip.decompress(Path('data/'+f+'.gz').read_bytes()))
def check(w,a):
    n=len(w['poses'])
    assert len(w['walls'])==11 and len(w['pillars'])==6
    assert len(a['times'])==len(a['paths'])==48
    assert len(base64.b64decode(a['cells']))==360*360*n*48
    assert all(len(seq)==1080 for seq in w['poses'])
    assert all(len(base64.b64decode(seq))==1080*512*2 for seq in w['rays'])
    assert all(t<=u for t,u in zip(a['events'],a['events'][1:]))
    assert all(math.isfinite(x) for seq in w['poses'] for p in seq for x in p)
    print(n, 'vehicles, max tilt per axis in degrees',[[round(max(abs(p[j]) for p in seq)*180/math.pi,1) for j in (3,4)] for seq in w['poses']])
for seed in ('17','42','83'):
    for mode in ('independent','reliable','lossy'):check(read(seed),read(seed+'-'+mode))
for case in ('solo','swarm'):check(*read(case))
