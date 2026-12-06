# Live LiDAR status on the Pi

Run from `environmental/`:

```bash
python3 lidar/lidar_test.py live --no-plot --area-file lidar/area.json --json
```

Standard output contains one UTF-8 JSON object per line, flushed for each
received rotation (about 10 Hz on the RPLIDAR C1). The consumer can read the
stream from a subprocess pipe. When a saved rectangle is specified, only
points inside the rectangle contribute to clustering.

| Field | Type | Meaning |
| --- | --- | --- |
| `t_monotonic_s` | Number, seconds | `time.monotonic()` on the Pi when Python receives the completed rotation, before point processing. Compare with timestamps taken on the same Pi using the same clock. |
| `cluster_present` | Boolean | At least one foreground cluster passed the size filter in this rotation. |
| `lidar_hint` | Boolean | The tracked foreground cluster has been long and still for the configured interval (5 s by default). |
| `cluster_extent_m` | Number, metres, or null | Median extent of the largest tracked cluster over the tracking window (farthest pair of visible points in the scan plane). Null until at least five scans of a cluster have been tracked. |
| `cluster_still_s` | Number, seconds, or null | Elapsed stillness of that cluster, from the same clock as `t_monotonic_s`. Zero while it moves, null while no tracked estimate is available. |

When a scan contains no cluster, both booleans are false. A consumer should
discard the last status if updates stop. The hint is a LiDAR observation for
fusion with the wearable motion event.
