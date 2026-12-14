# SLAM and simulator diagnostics

These are offline checks for [SAFMC-3D](../README.md), separate from the
17 viewer replays. They use simulated data. No tuning here changes firmware
defaults. Position and surface errors below are RMSE in centimetres.
Swarm summaries average the per-drone scores.

## Heading uncertainty sweep

Replay the same 48 nodes with four pairs of odometry and ICP yaw standard
deviations. Position uncertainties remain 8 cm and 3 cm. Smaller uncertainty
gives an edge more weight. The swarm uses [one input](../data/swarm-input.npz)
for both independent and reliable full collaboration. The [solo input](../data/solo-input.npz)
comes from a separate flight in the same arena.

| Setting | Odometry / ICP yaw | Independent XY | Collaborative XY | Solo XY | Solo surface |
|---|---|---:|---:|---:|---:|
| A (default) | 0.1° / 3° | 19.04 | 20.68 | 22.38 | 8.96 |
| B | 0.3° / 3° | 14.96 | 18.48 | 19.47 | 8.29 |
| C | 0.1° / 0.5° | 19.02 | 22.48 | 14.56 | 12.26 |
| D | 0.3° / 0.5° | 9.58 | 11.34 | 15.50 | 6.39 |

[Swarm rows](weights.csv) and [solo rows](solo-weights.csv) include accepted
constraints. D improved the average on these recordings. This is a calibration
candidate. Different hardware or heading drift may change the ranking.

## Scan projection and input quality

[Projection test](projection.csv) places the scan endpoints using truth sampled
at PX4 timestamps. It measures distance to the nearest continuous wall or
pillar surface before ICP. With clean depth the worst per-drone 95th percentile
was 0.32 cm. With noise it was 1.29 cm. The simulated and assumed mounting
geometry match, so this does not validate mounting errors on hardware.

[Input comparison](original.csv) keeps the default weights except for D.
Independent XY errors averaged 19.04 with recorded simulation inputs, 21.82
with clean depth, 6.38 with truth motion, and 8.91 with both replacements.
Clean depth restores the ideal rays after the initial pre-frame. Truth motion
is sampled at the original telemetry times, so it still includes timing error.
Cleaner measurements can change which matches pass ICP.

## Timing follow-up

[Offboard logs](offboard.csv) summarize two 72 s swarm trials. The first
used 0.6× speed, 35 ms loop sleep and 2 s preview intervals. Two drones
reported offboard loss. The second used 0.35×, 20 ms and 10 s respectively.
The longest logged gap fell from 1,096 to 324 ms. All three stayed in
offboard mode with the same one-second timeout. Multiple settings changed
together. A single repeat cannot isolate the cause or guarantee reliability.

The [repeat input](raw.npz) and [scores](repeat.csv) show 19.67 cm default
vs 14.72 cm D independent trajectory error. Drone 0 surface error increased
from 8.53 to 13.76 cm. These trials used arena 17.

## Constraint audit

[Scheduled-time measurements](full48.csv) and [sample-time measurements](timestamp-check.csv)
use different truth timestamps. Compare entries within each file. Node IDs
start at zero. The last column re-solves one fixed graph with a single edge
omitted. Blank values indicate no omission test. For drone 2, omitting the
41 to 40 sequential match reduced final independent error from 18.07 to
13.51 cm. Its sample-time relative error was 26.42 cm. In the final reliable
solve, all six peer matches had relative error at most 1.40 cm, but the
position targets also inherited sender error. These archived traces required
temporary solver instrumentation. Standard replays do not emit them.

## Reproduce from the repository root in Ubuntu

After the main setup, activate the same Python environment and run

```sh
python build_host.py
python diagnostics/weights.py data/swarm-input.npz build/weights.csv
python diagnostics/weights.py data/solo-input.npz build/solo-weights.csv
python diagnostics/compare.py data/swarm-input.npz build/original.csv
python diagnostics/compare.py diagnostics/raw.npz build/repeat-all.csv
python diagnostics/projection.py data/swarm-input.npz build/projection.csv
```

The repeat archive contains the first two conditions. The comparison script
also runs the three clean-input conditions. The offboard summary requires
the original PX4 ULogs, which are outside the repository.

## Token timing

[All nine network traces](token-timing.csv) include the three swarm
network profiles and two profiles for each lightweight seed. Measure
from startup through the last radio update at 70.9 s. The remaining
1.1 s of animation has no new network sample. The replay recreates
each recorded event using the real C token functions and scheduler.
It skips the payload bytes because scheduling uses packet type and
delivery status only. The script checks every recorded event against
the replay before reporting time spent with the holding flag set.

| Indoor swarm | D0 intervals / s held | D1 intervals / s held | D2 intervals / s held | No holder (s) |
|---|---:|---:|---:|---:|
| Reliable | 678 / 51.888 | 678 / 9.512 | 678 / 9.500 | 0 |
| Distance loss | 472 / 21.080 | 471 / 18.475 | 467 / 26.440 | 4.905 |
| Burst loss | 220 / 11.372 | 220 / 10.687 | 217 / 10.636 | 38.205 |

Every drone delivered 47 scans to two peers in every trace. A holding
interval can include waiting, delivery, acknowledgements and retries.
A grant includes initial ownership or recovery. The scheduler waits until
100 ms have passed since the same drone finished its previous payload phase.
D0 receives the token back early on a reliable link and often waits with
it. The reliable ring's median duration is 76 ms for D0 and 14 ms for
both D1 and D2. A screen refresh can miss a short turn.

In the distance-loss replay, D2 spent 10.710 s in payload timeouts vs
6.840 s for D1. Other waiting accounted for 11.195 s vs 7.784 s.
Successful payload exchanges took 2.212 s vs 2.234 s. Token delivery
accounted for 2.323 s vs 1.617 s. The scheduler clears the sender flag
before attempting a transfer, so some intervals have no holder. The
ring marks a completed delivery or regeneration and can keep highlighting
the last drone through a recovery gap. In burst mode the ring showed D2
for 36.568 s even though its holding flag was set for 10.636 s.

On Windows, from the repository root, build with the lightweight
[runner](../lightweight/run.ps1) using `-BuildOnly` and the firmware path.
From `lightweight/` run `python ../diagnostics/token_timing.py`. Output
goes to `lightweight/build/token-timing.csv`. These are simulated times.
Real Wi-Fi contention and ESP32 scheduling can change them.
