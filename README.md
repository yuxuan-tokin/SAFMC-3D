# SAFMC 3D Flight Lab

Explore the same arena in a WebGL flight view and a 5 cm occupancy grid.
The bundled sessions play locally without running Gazebo or PX4.

![Arena 17 with three drones, selected ToF rays, and a peer map](preview.png)

## Open the viewer

Install Node.js with npm and Python 3.10 or later. On Windows double-click
**start.cmd**. On Linux run `npm ci --omit=dev` once and then `python3 serve.py`.
The launcher opens a loopback-only browser tab. Keep its terminal open.
No online map service or external graphics CDN is needed after setup.

- Select **PX4 · Solo** or **PX4 · Swarm** to replay Gazebo flights in arena 17.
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

The live backend runs locally in Ubuntu 24.04 under WSL2. It uses PX4
v1.16.0 SITL, Gazebo Harmonic, the stock x500, and Python Gazebo transport
13 and msgs 10. Prepare the [PX4 Ubuntu build prerequisites](https://docs.px4.io/v1.16/en/dev_setup/dev_env_linux_ubuntu.html)
including GCC, CMake, Git, python3-venv and the Gazebo development packages.
The PX4 optical flow and camera plugins are optional for this model.
The launcher uses only simulation. Keep physical autopilots and other SITL
processes disconnected from local UDP ports 14540–14542.

From this repository in Ubuntu, run once on a new installation

```sh
bash setup.sh
```

The setup creates ~/SAFMC-PX4 and ~/SAFMC-core unless already present.
For a private core checkout, authenticate Git first or set SAFMC_HOME to
a local copy of [the matching SAFMC source](https://github.com/yuxuan-tokin/SAFMC_SWARM_SLAM/tree/71f47ad395a135da9c45518c968b06211f3b54af).
Use PX4_HOME to override the PX4 directory. Keep its Python environment in .venv.

Start the viewer, then run **one** of the following commands from Ubuntu.

```sh
bash launch.sh 17 1
# or, for a heavier run with three vehicles
bash launch.sh 17 3
```

Seeds 42 and 83 are also available. Choose **Gazebo live** after takeoff.
The backend writes a growing local session about once per simulated second.
The live preview interpolates between periodic updates. A slower simulation can cause pauses. Use **Last local run** for smooth
playback after the run. Run only one experiment at a time. A new run
overwrites live/session.gz. The bridge stops after 72 simulated seconds
or a 300 second wall-clock timeout. The launcher shuts down its simulation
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

The Gazebo runs send local position setpoints along the programmed routes
to PX4. Gazebo supplies the actual poses for the raycaster. PX4 supplies
local position and attitude for projection and graph nodes. Starting
offsets place each estimator in the shared frame. The world uses east,
north, up. The mapping frame uses north, east, down. The bridge adapts
the host harness for yaw and altitude and builds the original C components.
Five snapshots feed each of 48 nodes at 1.5 s intervals. The solver runs
every five nodes and at the end. The swarm uses the core experiment’s
simulated token schedule, C token state, peer scan and pose updates, and
distance loss probability min(0.85, 0.01 + 0.001 d²) per datagram.

**Limits.** This is an integration experiment. The stock GPS-aided x500
does not reproduce UREx mass, motor response or indoor localization.
Gazebo mode samples the latest available PX4 telemetry for synchronous
virtual sensors. It does not reproduce onboard timestamp interpolation,
sensor skew, or actual radio traffic. Under load, late samples can repeat.
The virtual rays intersect the arena geometry and floor, excluding other
vehicles. The live viewer reloads snapshots and may add CPU load.
The latest graph estimate ends at the last node, so it can lag the vehicle.
The 3D orange overlay places XY estimates at a nominal height of 1 m.

## Checks

Run `python check.py` to validate recording dimensions and time ordering.
Run `npm ci` and `node test.mjs` with Chrome installed for the browser smoke
test. The test loads local assets through Playwright and refreshes preview.png.
