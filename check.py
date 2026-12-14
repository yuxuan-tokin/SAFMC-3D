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
check(*read('solo'))
modes=('independent','reliable','lossy','map-only','map-lossy','px4','burst')
runs=[read('swarm-'+mode) for mode in modes]
for w,a in runs:
    check(w,a)
    assert w==runs[0][0] and a['raw']==runs[0][1]['raw']
assert not runs[0][1]['network']
assert runs[1][1]['network'][-1][1]==0 and runs[2][1]['network'][-1][1]>0
import hashlib
data=Path('data')
report=json.loads((data/'results.json').read_text())
assert hashlib.sha256((data/'swarm-input.npz').read_bytes()).hexdigest()==report['input_sha256']
for idx in (3,4):
    assert runs[idx][1]['paths']==runs[0][1]['paths']
    assert runs[idx][1]['network']==runs[idx-2][1]['network']
assert runs[5][1]['paths'][-1]==runs[5][1]['raw'] and not runs[5][1]['network']
assert not any(any(row) for row in runs[5][1]['commits'])
for mode in modes:
    result=report[mode]
    assert any(d['peer_constraints'] for d in result['drones']) == (mode in ('reliable','lossy','burst'))
    assert result['skipped_slots']==[] and len(result['drones'])==3
    assert result['rejected_sensor_frames']==report['independent']['rejected_sensor_frames']
    assert [d['px4_rmse_m'] for d in result['drones']]==[d['px4_rmse_m'] for d in report['independent']['drones']]
assert all(100<=b-a<=500 and i<j for a,b,i,j in runs[-1][1]['bursts'])
net=report['burst']['network']
assert 0<net['burst_lost']<=net['burst_sent']<=net['total_sent']
assert runs[-1][1]['network'][-1][:2]==[net['total_sent'],net['total_lost']]
for prefix,count in [('solo-',1),('',3)]:
    logs=json.loads((data/(prefix+'audit.json')).read_text())
    assert len(logs)==count
    for log in logs:
        for key,active in log['active'].items():
            if key in ('cs_opt_flow','cs_rng_hgt'):
                assert active>0
            else:
                assert active==0
print('Verified input digest, matched PX4 trajectories and indoor estimator flags')
