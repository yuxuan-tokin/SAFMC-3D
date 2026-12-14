"""Compare true surface cells detected in every selected mode, per drone."""
import base64, gzip, json, os, sys
from pathlib import Path
import numpy as np
from scipy.ndimage import distance_transform_edt

sys.path.insert(0, str(Path(os.getenv('SAFMC_HOME', Path.home()/'SAFMC-core'))/'experiments/swarm'))
from score import reference

root = Path(sys.argv[1] if len(sys.argv)>1 else 'data')
prefix = 'swarm-' if (root/'swarm-independent.gz').exists() else ''
cases = ['independent','map-only','reliable','lossy','map-lossy','px4']
distances = []
for mode in cases:
    with gzip.open(root/(prefix+mode+'.gz')) as f:
        world, run = json.load(f)
    _, surface, _ = reference(world['walls'], world['pillars'])
    grid = np.frombuffer(base64.b64decode(run['cells']), dtype='u1').reshape(-1,3,360,360)[-1]
    occupied = (grid==2) | (grid==4)
    assert all(x.any() for x in occupied)
    distances.append([distance_transform_edt(~x)[surface]*5 for x in occupied])

report = {}
for name, count in [('audit',4),('all',6)]:
    report[name] = {}
    dist = np.array(distances[:count])
    for limit in (15,30,50):
        common = np.all(dist<=limit, axis=0)
        assert common.any(axis=1).all()
        errors = {mode: float(np.mean([np.sqrt(np.mean(x[mask]**2)) for x,mask in zip(d,common)]))
                  for mode,d in zip(cases,dist)}
        report[name][limit] = dict(cells_per_drone=common.sum(axis=1).tolist(),mean_rmse_cm=errors)
print(json.dumps(report,indent=2))
