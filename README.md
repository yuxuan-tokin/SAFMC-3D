# SAFMC 3D Flight Lab

Explore the same arena in a WebGL flight view and a 5 cm occupancy grid.
The bundled sessions play locally without running Gazebo or PX4.

![Arena 17 with three drones, selected ToF rays, and a peer map](preview.png)

## Open the viewer

Install Node.js with npm and Python 3.10 or later. On Windows double-click
**start.cmd**. On Linux run `npm ci --omit=dev` once and then `python3 serve.py`.
The launcher opens a loopback-only browser tab. Keep its terminal open.
No online map service or external graphics CDN is needed after setup.

- Select **Indoor PX4 · Swarm** to switch between independent, reliable and
  lossy SLAM on one recorded three-drone flight in arena 17. **Indoor PX4 · Solo**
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

Gazebo targets 0.6× real time to give sensors CPU headroom. The live backend runs locally in Ubuntu 24.04 under WSL2. It uses PX4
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
a local copy of [the matching SAFMC source](https://github.com/yuxuan-tokin/SAFMC_SWARM_SLAM/tree/71f47ad395a135da9c45518c968b06211f3b54af).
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
The backend writes a growing local session every two simulated seconds.
The live preview interpolates between periodic updates. A slower simulation can cause pauses. Use **Last local run** for smooth
playback after the run. Run only one experiment at a time. A new run
overwrites live/session.gz. The bridge stops after 72 simulated seconds
or a 360 second wall-clock timeout. The launcher shuts down its simulation
processes when the bridge exits. Logs are in build/. Use replays or one
vehicle first on memory-constrained laptops. Close the viewer during
recording if resource use is high.

## How the recordings are made

The lightweight runs use the existing SAFMC host experiment, including
synthetic PX4 errors, 3D raycasting and the C mapping code. To regenerate
them on Windows, build the matching SAFMC experiment with its run.ps1,
then run `python export.py PATH_TO_SAFMC_SWARM_SLAM` here. The ray overlay
is resampled from the noiseless geometry at 15 Hz. SLAM uses the original
noisy, staggered sensor frames.

### Indoor simulation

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
status, per-sensor timestamps and separate PX4 histories. The three modes
restart SLAM and the simulated network. The core C code handles projection,
graph optimization, token state and occupancy. Python schedules the
packets. Each datagram has independent loss probability
`min(0.85, 0.01 + 0.001*d*d)` at separation d in metres in lossy mode.
There is no real Wi-Fi traffic, camera processing or simultaneous token
circulation in this test. The output includes individual .gz sessions,
results.json and audit.json. The 3D SLAM and PX4 paths use nominal height
1 m because the map is horizontal.

### Arena 17 indoor results

One 72-second, three-vehicle flight. Each number is the mean of three
per-drone scores. Raw PX4 horizontal RMSE was 17.1 cm. The final trajectory
uses 48 optimized nodes compared with Gazebo truth at their timestamps.

| Mode | Horizontal trajectory RMSE | Occupied surface RMSE | Known cells | Surface coverage |
|---|---:|---:|---:|---:|
| Independent | 19.5 cm | 10.6 cm | 23.4% | 24.4% |
| Reliable sharing | 20.8 cm | 11.3 cm | 53.4% | 50.5% |
| Distance-dependent loss | 20.8 cm | 11.0 cm | 53.4% | 51.0% |

Known cells include occupied and free cells. Surface error uses the distance
from each predicted occupied cell to the nearest simulated obstacle boundary
on the 5 cm grid. Coverage counts true boundary cells within 15 cm of a
predicted occupied cell. The maps cover different areas. Sharing more than
doubled coverage while trajectory and surface errors increased in this run.
Neither SLAM mode improved on raw PX4 trajectory RMSE.

Both sharing modes accepted six peer constraints across the group and
received 282 of 282 eligible scan deliveries (47 nodes × 6 directed links,
with the final node outside the exchange window). Loss dropped 823 of
11,451 datagrams, including 115 tokens. The protocol made 736 retries.
See [per-drone results](data/results.json) and [solo results](data/solo-results.json).

All three PX4 logs showed range and flow aiding in 72/72 status samples.
Drone 0 logged a gyro sample gap in optical flow. Drones 1 and 2 briefly
entered failsafe at 64.18 s (two logged samples each) before returning
to offboard control. The cause was not isolated. The replay retained that
motion in every mode. Timing checks rejected 1, 0 and 5 sensor frames
respectively, with no skipped graph slots. Peak absolute roll or pitch
was 5.8°, so this run does not stress large tilts.

### Repeating the bundled comparison

After setup, run these commands from this directory in Ubuntu.

```sh
source ~/SAFMC-115/.venv/bin/activate
python replay.py data/swarm-input.npz
```

This overwrites the mapping outputs in live/. The saved input fixes vehicle
motion and sensor noise. Each replay rebuilds the graphs and schedules
messages again. A fresh Gazebo flight can differ due to simulator timing.
The ULog checks apply to the original flight and are saved in data/audit.json.

### Checks

Run `python test_motion.py` in WSL after setup. Run `python check.py` for
bundled replay consistency and `npm ci` then `node test.mjs` with Chrome
installed for interactive controls and display checks.
