# Shared peer storage validation

We replayed identical inputs with [the previous firmware](https://github.com/yuxuan-tokin/SAFMC_SWARM_SLAM/tree/37cec6443b1e01854f26dd7dc82a1269c1bb8c54) and [the shared storage firmware](https://github.com/yuxuan-tokin/SAFMC_SWARM_SLAM/tree/c06c083cd58b019b5c50a295a9dc181e8f827ef2). The updated host passes a persistent map record to ICP. Use the matching firmware revision in setup.sh.

## Decision

No regression observed on paired inputs. The advantage is lower RAM and a longer matching history. No observed accuracy improvement. A new match against an older scan can change the trajectory on other routes, including the possibility of a false loop closure.

| Test | Outcome |
|---|---|
| Lightweight seeds 17, 42, 83, independent, reliable and lossy | All nine sets of saved arrays and scores agree |
| Gazebo/PX4 recorded solo and seven swarm modes | All metrics and all seven swarm playback payloads agree |
| Flight 39 and 40, independent and reliable collaboration | Same map and trajectory histories, with the build ID excluded |
| 19 recorded flights, 8×8 preprocessing | Identical flight and per-node CSVs |
| 100 ms, 120 ms, 120 ms with deduplication | Replay data matched the earlier age-study files by SHA-256 before the local commit. Only 100 ms is the firmware default |
| Weight sweeps, ideal input diagnostics, repeat flight, projection, token timings | Corresponding result tables matched |
| Five CTest suites, three forced handovers, host motion tests | Passed |
| ESP-IDF 6.1 ESP32-S3 build | Passed in a disposable copy with collaboration enabled. No flashing or radio test |

[All 17 scores](scores.csv) · [92 comparison checks](checks.csv)

## Limits of the comparison

The simulator used saved Gazebo/PX4 streams to hold flight behavior fixed. Python simulated radio scheduling. These runs exclude live flight, radio traffic and the ESP32 runtime. The host renderer reads its own array of persistent scans. The ESP uses a peer mutex and locked grid insertion. A 25-member synthetic C test exercises 1,536 peer references, with reused immutable fixture geometry. It does not allocate 25 full grid layers or model their radio traffic.

In the 128-scan regression, scan one could still match after 127 subsequent arrivals. In the 25-member test, losing the latest matching peer made the oldest match eligible again. This explains why an older test expecting 64 ICP attempts after session replacement now expects 65, including the surviving older reference. Existing solves still limit peer factors to one per non-anchor node.

The ESP32-S3 compiler measured the optional peer graph at 140,796 versus 57,596 bytes, saving 83,200 bytes or 81.25 KiB. Grid storage is unchanged. The lowest ID normally allocates no peer graph. [Target sizes](sizes.log)

The reliable swarm replay ran seven paired times in alternating order after compilation. Excluding warmup, 180 PC solve calls per version gave median 4.83 to 4.67 ms, 95th percentile 24.40 to 23.78 ms. These are host measurements with scheduling noise. More overlapping scans could increase search time significantly. Test worst-case latency, free PSRAM and peer restarts on hardware before deployment. [Timing samples](timing.csv)

The earlier performance concern remains. Recorded Gazebo swarm independent and reliable XY RMSE averaged 19.04 and 20.65 cm. Sharing increased known area from 23.40% to 53.57% while surface RMSE rose from 10.26 to 11.26 cm. The storage change did not fix that. The flight viewer uses fitted headings and an incomplete wall sketch.
