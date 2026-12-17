# Current replay results � 7b34e73

100 ms frame age, 4 cm peer fit, 1 m in-flight correction limit. Mean of drone RMSEs in the fixed simulator world with known starts. No per-drone post-fit. Gazebo inputs are saved flights. Earlier diagnostics and figures below are historical. Use firmware-revision.txt for the current checkout.

| Case | Final trajectory cm | Occupied surface cm |
|---|---:|---:|
| Solo independent | 18.55 | 11.75 |
| Swarm independent | 21.41 | 12.00 |
| Swarm reliable | 20.14 | 14.13 |
| Swarm lossy | 20.06 | 13.87 |
| Swarm map-only | 21.41 | 14.07 |
| Swarm map-lossy | 21.41 | 13.93 |
| Swarm px4 | 17.07 | 7.11 |
| Swarm burst | 21.53 | 14.77 |
| 17 independent | 14.22 | 9.72 |
| 17 reliable | 11.42 | 8.85 |
| 17 lossy | 11.42 | 9.12 |
| 42 independent | 19.90 | 11.22 |
| 42 reliable | 16.67 | 11.16 |
| 42 lossy | 16.67 | 11.51 |
| 83 independent | 17.60 | 7.42 |
| 83 reliable | 18.63 | 8.49 |
| 83 lossy | 18.63 | 8.48 |

## Earlier release notes and setup

# SAFMC 3D Flight Lab

Explore the same arena in a WebGL flight view and a 5 cm occupancy grid.
The bundled sessions play locally without running Gazebo or PX4.

![Arena 17 with three drones, selected ToF rays, and a peer map](preview.png)

## Shared peer scans

Drone 2 can use up to 64 scans from Drone 0 and 64 from Drone 1 for ICP.
The grid keeps the points once per peer and node. ICP reads those same points.
The local graph still holds 64 nodes. All group members contribute to the map,
and only lower IDs provide peer matches.

All 92 paired checks matched. The optional peer graph saves 81.25 KiB on
ESP32-S3. [Results and limitations](diagnostics/storage/README.md).

## Experiment directory

This repository owns both simulators, their shared radio and scoring code,
inputs, viewer and results. The [firmware repository](https://github.com/yuxuan-tokin/SAFMC_SWARM_SLAM)
owns the C algorithms and ESP32-S3 integration. Both simulators compile
the same motion history, projector, ICP, pose graph, occupancy and peer code.
The PC bindings and simulated radio replace hardware acquisition and UDP tasks.

| Experiment | Setup and question | Result |
|---|---|---|
| [Lightweight](lightweight/README.md) | Three scripted routes in each of arenas 17, 42 and 83. Compare independent, reliable and distance-loss mapping. | [Nine runs](lightweight/results.json). Sharing raised known area from 23–24% to 53–55%. Surface error fell on seed 17 only. |
| [Gazebo solo](data/solo-results.json) | One X500 with PX4 in arena 17. Check local SLAM without peers. | PX4 21.27 cm vs SLAM 22.38 cm trajectory RMSE. Surface RMSE 8.96 cm, known area 24.00%. |
| [Gazebo swarm](#arena-17-indoor-results) | One three-drone flight in arena 17 replayed seven ways. Compare mapping, peer ICP and packet loss. | [Seven runs](data/results.json). Map sharing doubled known area. N2 required six token recoveries. |
| [Diagnostics](diagnostics/README.md) | Change motion inputs, depth noise, PGO weights or simulator timing. Inspect individual constraints. | The heading weights affected accuracy. The slower flight completed without a logged offboard loss. |

The viewer has **17 bundled replays**. Modes on the same input are paired
comparisons. The three lightweight seeds vary geometry and noise together.
Only the Gazebo runs use PX4 SITL. The simulator generates virtual ToF
measurements in both cases. The browser draws recorded results.

- [lightweight/](lightweight/) contains the Python simulator, C host bindings,
  shared arena, routing, network and scoring modules, videos and metrics.
- [world.py](world.py), [bridge.py](bridge.py) and [launch.sh](launch.sh)
  generate and fly Gazebo scenes. [build_host.py](build_host.py) adapts the
  local host bindings for variable height, yaw and telemetry timestamps.
- [replay.py](replay.py) runs the comparisons. [data/](data/) holds recorded
  inputs and viewer sessions. Generated sessions go into the ignored
  `live/` folder. [common.py](common.py) compares matched surfaces.

## Token passing

The ring tracks the most recent reported recipient or recovery. It can
stay visible while nobody holds the token. In the default lossy swarm
replay, D1 held the token for 18.475 s over 471 intervals. D2 held it
for 26.440 s over 467 intervals. Both sent 94 unique scan deliveries,
as did D0. See [timing and retries](diagnostics/README.md#token-timing)
for all three network conditions and the difference between display time
and ownership.

## Open the viewer

Install Node.js with npm and Python 3.10 or later. On Windows double-click
**start.cmd**. On Linux run `npm ci --omit=dev` once and then `python3 serve.py`.
The launcher opens a loopback-only browser tab. Keep its terminal open.
No online map service or external graphics CDN is needed after setup.

- Select **Indoor PX4 · Swarm** to compare seven mapping modes on one recorded three-drone flight in arena 17. **Indoor PX4 · Solo**
  shows a separate single-vehicle check. Blue traces PX4 estimates at the nodes.
- Select **Arena 17**, **42** or **83** for the lightweight simulator.
  Choose independent, reliable sharing or distance-dependent loss.
- Click **Play**, scrub the timeline or change speed. Drag to orbit, right-drag
  to pan and scroll to zoom. **Follow** moves the camera with the selected drone.
  The drone models are enlarged for visibility. Motion and rays use metres.
- The mint path is ground truth. Orange joins the latest estimated graph
  nodes. The graph revises earlier positions when optimization succeeds.
  The grid shows local free cells in blue, occupied cells in cream, and
  peer-only cells in violet and pink. The counter shows accepted solves.
- A yellow ring indicates the last observed token recipient or regeneration.
  It can persist while a transfer is uncertain. Network counters update
  at graph snapshots. They are group totals.
- Select one of eight ToF sensors or all rays. The 8×8 inspector shows
  ideal per-zone geometry at the displayed true attitude. Hover over a cell.
  Red exceeds ±10° world elevation. Yellow is in band but has no hit within
  0.30–2.50 m ray range. Green meets those two checks. Column agreement,
  noise, validity and median selection can still change what enters ICP.

## Headless PX4 and Gazebo

Gazebo targets 0.35× real time to give sensors CPU headroom. The live backend runs locally in Ubuntu 24.04 under WSL2. It uses PX4
v1.15.4 SITL, Gazebo Harmonic, the stock x500, and Python Gazebo transport
13 and msgs 10. Prepare the [PX4 Ubuntu build prerequisites](https://docs.px4.io/v1.15/en/dev_setup/dev_env_linux_ubuntu.html)
including GCC, CMake, Git, python3-venv and the Gazebo development packages.
The PX4 optical flow and camera plugins are optional for this model.
The launcher uses only simulation. Keep physical autopilots and other SITL
processes disconnected from local UDP ports 14540–14542.

From this repository in Ubuntu, run once on a new installation

```sh
bash setup.sh
```

The setup creates ~/SAFMC-115 and ~/SAFMC-core unless already present.
For a private core checkout, authenticate Git first or set SAFMC_HOME to
a local copy of [the matching SAFMC source](https://github.com/yuxuan-tokin/SAFMC_SWARM_SLAM/tree/eb8c2902fee89118b970a847c339c5bd38a87dfd).
New clones use the revision in firmware-revision.txt. Both build paths check that revision. For an existing checkout, use a clean worktree at 7b34e73 and set SAFMC_HOME to that directory. The build leaves other revisions untouched.
We reran the nine lightweight cases and eight saved Gazebo/PX4 cases with eb8c290. All 17 score rows agree with the [shared storage validation](diagnostics/storage/scores.csv). The simulator supplies positions directly. The firmware change disables jump correction in the MAVLink receiver, which the synthetic streams bypass.
For real ESP telemetry and the three initial heading assumptions see the private [flight replay repository](https://github.com/yuxuan-tokin/SAFMC-Flight-Replay).

Use PX4_HOME to override the PX4 directory. Use a dedicated
checkout because setup patches its Gazebo bridge and x500 startup profile.
Set SAFMC_ENV to reuse a Python virtual environment or leave it unset to
use .venv in that checkout.

Start the viewer, then run **one** of the following commands from Ubuntu.

```sh
bash launch.sh 17 1
# or, for a heavier run with three vehicles
bash launch.sh 17 3
```

Seeds 42 and 83 are also available. Choose **Gazebo live** after takeoff.
The backend writes a growing local session every ten simulated seconds.
The live preview interpolates between periodic updates. A slower simulation can cause pauses. Use **Last local run** for smooth
playback after the run. Run only one experiment at a time. A new run
overwrites live/session.gz. The bridge stops after 72 simulated seconds
or a 360 second wall-clock timeout. The launcher shuts down its simulation
processes when the bridge exits. Logs are in build/. Use replays or one
vehicle first on memory-constrained laptops. Close the viewer during
recording if resource use is high.

## How the recordings are made

See the [lightweight setup and seed results](lightweight/README.md). Run
`python export.py` at this repository root after the lightweight build. The ray overlay
is resampled from the noiseless geometry at 15 Hz. SLAM uses the original
noisy, staggered sensor frames.

### Indoor simulation

The [arena and route description](lightweight/README.md) also applies here.
Gazebo follows the same waypoints through PX4 position commands. Actual
motion can deviate from them. The solo input is [solo-input.npz](data/solo-input.npz).
The seven swarm modes share [swarm-input.npz](data/swarm-input.npz).
The original swarm recording predates the slower timing defaults. A fresh
three-drone flight runs the seven comparisons at completion. The live
preview shows distance-dependent loss. The viewer's named swarm modes load
the bundled input's results, while Last local run loads the local preview.

PX4 flies position setpoints. Sensor observations flow into the estimator,
and its position and quaternion feed mapping. No map correction reaches
navigation. The X500 mass, geometry, motors and hover thrust remain unchanged.
The simulator uses the UREx roll and pitch gains of 6.5, yaw gain of 2.8,
horizontal position gain of 0.95, horizontal velocity gains and 45° tilt
limit. See patch_px4.py for the full list. It keeps the experiment route
speed of 0.68 m/s and does not copy the real airframe's speed cap or
hardware calibration.

The simulator disables GPS, magnetometer, barometer and external vision
aiding. The downward range and flow models use the floor and true motion
to generate measurements. No true position enters the EKF as a position fix.
Every roughly 20 ms the bridge projects body displacement onto a flat floor
at the slant range and adds the apparent rotation. PX4 compensates angular
motion using its gyro. Ground texture, lighting, motion blur and flow
dropouts are not simulated. The model assumes 0.3% flow scale error, Gaussian
flow noise of 0.005 rad/s SD and 5 mm range noise SD. It uses the standard
Gazebo IMU noise plus a constant forward acceleration bias of 0.002 m/s²
and initial yaw-rate bias of 0.01°/s.

**Heat.** The synthetic sensor warms from 25°C toward 35°C with a 60 s
time constant. The additional yaw-rate offset is
`SAFMC_THERMAL_DPS * (1 - exp(-seconds/60))`. The default is +0.1°/s at
full warm-up. Set `SAFMC_THERMAL_DPS=0 bash launch.sh 17 3` to remove the
thermal component for a new flight. The EKF can estimate some bias, so
the injected rate is not the resulting drift. The physical board has
not been thermally calibrated for this model.

**Timing.** The bridge requests MAVLink position and attitude quaternion
at 15 Hz and records each stream's own PX4 boot timestamps. Gazebo and
PX4 SITL use the simulation clock. Eight ToF sensors sample at 15 Hz,
staggered by 7 ms per sensor. Depth noise is 12 mm SD with 2% invalid
zones. The C motion history interpolates position and quaternion at each
capture using up to 60 ms of lookahead from the snapshot. It rejects
unbracketed data, gaps over 110 ms and ToF frames older than 100 ms.
As onboard, the snapshot reference is the most recent state at snapshot
time. Each node collects five snapshots 80 ms apart. Nodes start 1.5 s
apart. The solver runs every fifth node and once at the end. If a reference
state is entirely missing the harness skips that slot for all drones.
The viewer uses ideal range geometry for inspecting beams. It draws all
eight sensors at a common rendering pose.

**Reproduction.** After a flight the launcher checks estimator status in
each PX4 ULog and replays live/raw.npz. To repeat the mapping without flight,
activate the simulation environment and run `python replay.py live/raw.npz`.
The input contains truth for evaluation and radio distance, noisy depths and
status, per-sensor timestamps and separate PX4 histories. The seven swarm modes
restart SLAM and the simulated network. The core C code handles projection,
graph optimization, token state and occupancy. Python schedules the
packets. Each datagram has independent loss probability
`min(0.85, 0.01 + 0.001*d*d)` at separation d in metres in lossy mode.
There is no real Wi-Fi traffic, camera processing or simultaneous token
circulation in this test. The output includes individual .gz sessions,
results.json and audit.json. The 3D SLAM and PX4 paths use nominal height
1 m because the map is horizontal.

### N2 burst loss

In **Indoor PX4 · Swarm**, choose **Full · burst loss (N2)**. Each pair
shares interference windows in both directions. The mean quiet interval is
10 simulated seconds (exponential), followed by a uniformly sampled
100–500 ms burst. During a burst every packet, including retries and ACKs,
has a 90% chance of loss. Otherwise the usual distance model applies.
These are stress-test assumptions. The viewer shows affected pairs during
each window. See `burst.network` in [results](data/results.json) for counts.
The N2 flight lost 65 of the 72 packets sent during bursts and 427 of
6,330 overall. All 282 eligible scan deliveries arrived, despite six
recoveries with gaps of about six seconds. N1 lost 823 of 11,451 with no
leader recoveries. Different traffic totals reflect the stalled turns.
This comparison does not hold the total loss rate constant.

### Arena 17 indoor results

The same 72-second flight supplies all seven modes. The simulator now uses
the difference between optimized yaw and PX4 yaw for both rotation and
translation when anchoring subsequent nodes after PGO. Earlier results
used the absolute optimized yaw in the translation calculation. This fix
affects the PC simulator. The onboard code already used relative yaw.

**Sharing scans roughly doubled coverage.** Adding peer ICP increased
trajectory and surface error on this flight. Sharing without peer ICP
also marked more true obstacles as free, so no single mode won every metric.

| Viewer mode | Trajectory RMSE | Occupied surface RMSE | Known cells | Surface coverage | False-free |
|---|---:|---:|---:|---:|---:|
| PX4 only | 17.07 cm | 7.11 cm | 23.53% | 28.60% | 0.119% |
| Independent | 19.04 cm | 10.26 cm | 23.40% | 23.83% | 0.072% |
| Map only · reliable | 19.04 cm | 9.51 cm | 53.53% | 52.89% | 0.398% |
| Full · reliable | 20.65 cm | 11.26 cm | 53.57% | 50.93% | 0.200% |
| Map only · lossy | 19.04 cm | 9.45 cm | 53.38% | 54.71% | 0.278% |
| Full · lossy | 20.65 cm | 10.99 cm | 53.54% | 51.74% | 0.205% |
| Full · burst loss (N2) | 17.83 cm | 9.42 cm | 53.53% | 56.32% | 0.264% |

PX4 only projects scans at raw PX4 poses without optimization. Independent
runs local ICP and PGO. Map only adds peer scans and pose updates to the
occupancy grid while keeping optimization local. Full also matches scans
from lower-ID peers. Map only and Full use identical packet schedules within
each network condition. The reliable and distance-loss Full runs each had six peer constraints
in the final solve.

Each entry averages three per-drone scores. Trajectory RMSE compares the
final 48 horizontal positions with Gazebo truth at scheduled node times.
The latest PX4 position could be up to 60 ms older. Known cells include free
and occupied cells. Surface RMSE measures each occupied cell's distance to
the nearest true obstacle boundary on the 5 cm grid. Coverage counts true
boundary cells within 15 cm of a predicted occupied cell. False-free is the
fraction of predicted free cells that lie inside true obstacles.

#### Matched obstacle surfaces

For each drone, keep true surface cells with a predicted occupied cell
within the specified distance in every mode in the table below. Measure
the distance from those same true cells to each map, compute RMSE per drone
and average. At 30 cm the comparison includes 693, 504 and 705 cells for
drones 0, 1 and 2. These scores exclude missed surfaces and can overlook
spurious obstacles. Read them alongside coverage and false-free rates.

| Cutoff | Independent | Map only · reliable | Full · reliable | Full · lossy |
|---|---:|---:|---:|---:|
| 15 cm | 7.40 cm | 6.15 cm | 7.57 cm | 7.56 cm |
| 30 cm | 11.38 cm | 9.41 cm | 10.45 cm | 10.36 cm |
| 50 cm | 16.18 cm | 12.99 cm | 13.80 cm | 13.70 cm |

[Matched scores](data/common.json) include this four-mode audit and a
separate six-mode comparison. Both exclude N2. Adding modes changes which cells qualify.

All sharing runs received 282 of 282 eligible scan deliveries (47 nodes ×
6 directed links, with the final node outside the exchange window).
Each distance-only lossy run dropped 823 of 11,451 datagrams, including 115 tokens,
and made 736 retries. See [per-drone results](data/results.json)
and [separate solo flight](data/solo-results.json).

All three PX4 logs showed range and flow aiding in 72/72 status samples.
Drone 0 logged a gyro sample gap in optical flow. Drones 1 and 2 briefly
entered failsafe at 64.18 s (two logged samples each) before returning
to offboard control. The logged trigger was loss of the offboard control stream. The underlying delay remains unexplained. See the [follow-up](diagnostics/README.md). The replay retained that
motion in every mode. Timing checks rejected 1, 0 and 5 sensor frames
respectively, with no skipped graph slots. Peak absolute roll or pitch
was 5.8°, so this run does not stress large tilts.

### Limits and next experiments

This is a paired algorithm comparison on one route set, one layout and
one loss realization. The three drones share observations and cannot be
treated as independent flights. The simulated ToF sees static geometry
only. Two vehicles came within 0.63 m, where real sensors might see a peer.
The clock model omits ESP32 synchronization failures. The radio model
omits access-point placement, queues, burst loss and hardware processing time.

Before drawing field conclusions, investigate the failsafe and individual
ICP matches against truth. Repeat across layouts, sensor seeds and ID
assignments. Test turns, higher tilt, moving peers, different sensor
mounting errors, flow dropouts and temporary disconnections. Measure
delivery latency, token circulation, memory and execution time on hardware.
These checks remain open.

### Repeating the bundled comparison

After setup, run these commands from this directory in Ubuntu.

```sh
source ~/SAFMC-115/.venv/bin/activate
python build_host.py
python replay.py data/swarm-input.npz
python common.py live > live/common.json
```

This overwrites the mapping outputs in live/. The saved input fixes vehicle
motion and sensor noise. Each replay rebuilds the graphs and schedules
messages again. A fresh Gazebo flight can differ due to simulator timing.
The ULog checks apply to the original flight and are saved in data/audit.json.

### Checks

Run `python test_motion.py` in WSL after setup. Run `python check.py` for
bundled replay consistency and `npm ci` then `node test.mjs` with Chrome
installed for interactive controls and display checks.
