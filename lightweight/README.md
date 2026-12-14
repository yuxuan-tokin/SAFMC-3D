# Lightweight swarm experiments

[Back to the simulation overview](../README.md) · [Firmware dependency](https://github.com/yuxuan-tokin/SAFMC_SWARM_SLAM)

The three modes use the same sensor stream for each seed. Independent uses local
SLAM only. Reliable and lossy share scans and run peer ICP with perfect or
distance-dependent delivery respectively. The X500 and PX4 are absent here.
The host calls the same C algorithms as the Gazebo experiment.


[Seed 17 video](seed-17.mp4) · [Seed 42 video](seed-42.mp4) · [Seed 83 video](seed-83.mp4) · [Per-drone results](results.json)

![Final comparison for seed 17](seed-17.png)

Each movie shows the independent and lossy trials together at 3× speed. Top row shows
individual maps. Bottom row shows group maps with loss. Mint follows the true path
continuously. Orange follows the latest estimated graph, including revisions
to earlier nodes. Purple and pink mark cells known only through peers.
Each PGO counter counts accepted solves, including the final solve.

| Seed | Mode | XY RMSE (cm) | Occupied surface RMSE (cm) | Known area | Surface coverage within 15 cm | Final peer constraints by drone 0 / 1 / 2 |
|---|---|---:|---:|---:|---:|---|
| 17 | Independent | 12.41 | 9.18 | 23.14% | 26.36% | 0 / 0 / 0 |
| 17 | Reliable | 9.35 | 7.59 | 53.12% | 56.49% | 0 / 2 / 2 |
| 17 | Lossy | 8.85 | 8.25 | 53.12% | 59.73% | 0 / 2 / 2 |
| 42 | Independent | 21.44 | 11.70 | 23.33% | 24.94% | 0 / 0 / 0 |
| 42 | Reliable | 15.56 | 12.19 | 53.11% | 50.19% | 0 / 2 / 2 |
| 42 | Lossy | 15.46 | 12.76 | 53.16% | 50.35% | 0 / 2 / 2 |
| 83 | Independent | 18.34 | 8.50 | 23.66% | 25.74% | 0 / 0 / 0 |
| 83 | Reliable | 18.60 | 8.77 | 54.58% | 58.13% | 0 / 3 / 3 |
| 83 | Lossy | 18.60 | 8.73 | 54.55% | 58.13% | 0 / 3 / 3 |

Both sharing modes use peer ICP and the same token schedule rules. Sharing
more than doubled known area on every seed. With loss, trajectory error
fell on 17 and 42 but rose slightly on 83 relative to solo mapping.
Occupied surface error improved only on 17. These trials cannot separate
the effects of sharing and peer ICP or establish that loss improves SLAM.

**Radio model.** Each datagram including each ACK and retry gets an independent
loss draw with probability `min(0.85, 0.01 + 0.001*d*d)`. Here d is the true
separation in metres at the latest 24 Hz simulation sample. All drones fly
at the same height. This synthetic stress test uses 2 ms successful exchanges
and 45 ms timeouts. It omits walls in the radio model, interference, burst
losses, socket queues and concurrent token circulation. The reliable mode
sets loss to zero. See [packet counters](network.json).

| Separation | Lost / sent | Loss |
|---|---:|---:|
| Under 5 m | 178 / 13,555 | 1.31% |
| 5 to under 10 m | 665 / 9,174 | 7.25% |
| 10 m or more | 1,146 / 6,579 | 17.42% |

Of 24 handovers without an ACK after three tries, 13 checks confirmed
receipt, five confirmed a missed return to the leader and six went
unanswered. Six leader recoveries completed. No confirmed intermediate
skips occurred naturally. Run `python test_network.py` from `lightweight/`
after building for forced failures. Each shared trial received 282 unique
scan deliveries by the final snapshot. Six more would require sending the
last node from each drone to both peers after the simulation cutoff.

**Scoring.** Rows average three per-drone metrics equally. Position RMSE
uses final corrected XY at all 48 node timestamps against simulated truth.
Map RMSE uses distances from occupied cell centres to the nearest reference
surface cell on the 5 cm raster at flight height. Unknown and free cells
are excluded from this distance. Known area includes free and occupied
cells. Surface coverage counts reference surface cells within 15 cm of a
predicted hit. Different coverage changes the cells scored.

**Arena.** Based on SAFMC 2027 Category Swarm Challenge Booklet pp. 10–12.
The 18 × 18 m field has a 5 m start strip, then 11 × 6.5 m known and
7 × 6.5 m reporting areas, then an 18 × 6.5 m unknown area. Modelled
surfaces include the floor, three perimeter walls, two opposing inner
wall structures, two randomly shifted unknown-area walls and six seeded
pillars. Walls are 2 m high with assumed 20 cm thickness and at least
2 m between separate structures. Pillars are 30 cm across and 2 m high
with 50 cm diameter, 15 cm high bases. Clearance is at least 1.5 m
from bases to walls and other bases. Netting is transparent to simulated
rays. Victims, fires, reporting tasks and drone occlusion are omitted.

**Inputs.** Three staggered starts share a corridor before splitting west,
centre and east. The vehicles fly programmed routes at 1 m altitude,
fixed yaw, 0.68 m/s cruise and 0.32 s ramps. Acceleration determines roll
and pitch. Each seed reuses identical measurements across modes. Synthetic
Gaussian noise uses 12 mm ToF depth SD, 2% independent invalid zones,
3 mm PX4 horizontal jitter per axis, 0.25° tilt SD, per-axis velocity bias
SD 0.005 m/s and random-walk SD 2 mm per 15 Hz step. No flight logs used.

**Execution.** The host compiles the repository C motion history, projector,
ICP, graph solver, peer constraints, occupancy and token state functions.
Python schedules serial turns and simulated datagrams with synchronized
timestamps and known starts. It does not execute the ESP socket task or
model CPU contention. Each node has
five snapshots 80 ms apart. Nodes start every 1.5 s. Solves run every five
nodes and at finish. No future scans enter a solve. The viewer reads only
saved states. Seed selection varies the room and noise together.

**Reproduce on Windows.** Use PowerShell 7, Miniforge GCC with winpthreads
in the cde1302-laptop environment, and Python with numpy, scipy, Pillow
and imageio-ffmpeg. From the simulation repository root, run `./lightweight/run.ps1 -Core C:/path/to/SAFMC_SWARM_SLAM`. Then run `python export.py` to refresh the viewer files. The build folder holds transient snapshots for video rendering.
