import json
import math
import unittest

from dashboard import Dashboard
from fusion import GRAVITY
from live_fusion import LiveInputs
from ml_score import FEATURES, MlModel, MlScorer, window_features


def spec(**changes):
    base = {
        "name": "test", "features": list(FEATURES),
        "fill": [1, 0, 0, 0, 1, 0.5, 0, 0], "center": [0] * 8, "scale": [1] * 8,
        # Only the median cluster extent matters: p >= 0.5 above 0.6 m.
        "intercept": -6.0, "coef": [0, 0, 0, 0, 0, 10.0, 0, 0],
        "threshold": 0.5, "consecutive_windows": 3,
        "window_seconds": 2.0, "stride_seconds": 1.0, "max_wearable_gap_seconds": 0.25,
        "min_wearable_samples": 20, "min_lidar_scans": 5, "min_span_seconds": 1.5,
    }
    base.update(changes)
    return base


def feed(scorer, seconds, extent=1.0, wearable_gap=None, lidar_fields=True):
    """50 Hz wearable at rest, 10 Hz LiDAR, both starting at t=100 s. extent may be a function of t."""
    t = 100.0
    for i in range(int(seconds * 50)):
        ts = t + i / 50
        if wearable_gap and wearable_gap[0] <= ts < wearable_gap[1]:
            continue
        scorer.wearable(ts, (0.0, 0.0, GRAVITY))
    for i in range(int(seconds * 10)):
        status = {"t_monotonic_s": t + i / 10, "cluster_present": True, "lidar_hint": False}
        if lidar_fields:
            ts = t + i / 10
            status.update(cluster_extent_m=extent(ts) if callable(extent) else extent,
                          cluster_still_s=float(i) / 10)
        scorer.lidar(status)


class ModelTest(unittest.TestCase):
    def test_rejects_other_feature_order(self):
        with self.assertRaises(ValueError):
            MlModel(spec(features=list(reversed(FEATURES))))

    def test_rejects_invalid_parameters(self):
        for change in ({"scale": [0] * 8}, {"threshold": 1.5}, {"coef": [math.nan] * 8},
                       {"consecutive_windows": 0}, {"fill": [1, 2]}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                MlModel(spec(**change))

    def test_missing_feature_uses_fill_value(self):
        model = MlModel(spec())
        features = [1, 0, 0, 0, 1, math.nan, 0, 1]
        self.assertAlmostEqual(model.probability(features), 1 / (1 + math.exp(1.0)))


class FeatureTest(unittest.TestCase):
    def test_resting_sensor_and_geometry(self):
        wearable = [(i / 50, 0.0, 0.0, GRAVITY) for i in range(50)]
        scans = [(0.0, 0.8, 1.0), (0.1, 1.0, 2.0), (0.2, None, None)]
        peak, variation, x, y, z, extent, still, missing = window_features(wearable, scans)
        self.assertAlmostEqual(peak, 1.0)
        self.assertAlmostEqual(variation, 0.0)
        self.assertEqual((x, y), (0.0, 0.0))
        self.assertAlmostEqual(z, 1.0)
        self.assertAlmostEqual(extent, 0.9)
        self.assertEqual((still, missing), (2.0, 0.0))

    def test_no_geometry_is_flagged_not_zero(self):
        wearable = [(0.0, 0.0, 0.0, GRAVITY), (0.02, 0.0, 0.0, GRAVITY)]
        features = window_features(wearable, [(0.0, None, None)])
        self.assertTrue(math.isnan(features[5]) and math.isnan(features[6]))
        self.assertEqual(features[7], 1.0)


class ScorerTest(unittest.TestCase):
    def test_event_after_three_consecutive_windows(self):
        scorer = MlScorer(MlModel(spec()), keep_history=True)
        feed(scorer, 8)
        events = scorer.tick(107.9)
        self.assertEqual([round(t, 6) for t, _ in events], [104.0])
        self.assertEqual(scorer.snapshot(105.0)["suspected"], True)

    def test_short_cluster_stays_below_threshold(self):
        scorer = MlScorer(MlModel(spec()))
        feed(scorer, 8, extent=0.4)
        self.assertEqual(scorer.tick(107.9), [])
        self.assertLess(scorer.last["probability"], 0.5)

    def test_waits_for_late_lidar_lines(self):
        scorer = MlScorer(MlModel(spec()), keep_history=True)
        feed(scorer, 8)
        scorer.tick(102.4)
        self.assertEqual(scorer.history, [])
        scorer.tick(102.5)
        self.assertEqual(len(scorer.history), 1)

    def test_wearable_gap_skips_windows_and_breaks_the_run(self):
        scorer = MlScorer(MlModel(spec()), keep_history=True)
        feed(scorer, 10, wearable_gap=(103.2, 103.6))
        events = scorer.tick(109.9)
        skipped = [index for index, _, p in scorer.history if p is None]
        self.assertEqual(skipped, [2, 3])
        # windows 0-1 are only two in a row; windows 4-6 complete the run at 108 s
        self.assertEqual([round(t, 6) for t, _ in events], [108.0])

    def test_lidar_without_geometry_fields_disables_scoring(self):
        scorer = MlScorer(MlModel(spec()), keep_history=True)
        feed(scorer, 8, lidar_fields=False)
        self.assertEqual(scorer.tick(107.9), [])
        self.assertEqual(scorer.history, [])
        self.assertIs(scorer.snapshot(108.0)["geometry"], False)

    def test_startup_buffers_stay_bounded_and_scoring_resumes(self):
        for missing in ("wearable", "lidar", "geometry"):
            with self.subTest(missing=missing):
                scorer = MlScorer(MlModel(spec()))
                for i in range(3000):
                    t = 40 + i / 50
                    if missing != "wearable":
                        scorer.wearable(t, (0.0, 0.0, GRAVITY))
                    if missing != "lidar" and i % 5 == 0:
                        status = {"t_monotonic_s": t}
                        if missing != "geometry":
                            status.update(cluster_extent_m=1.0, cluster_still_s=2.0)
                        scorer.lidar(status)
                    scorer.tick(t)
                self.assertLessEqual(len(scorer.wearable_samples), 126)
                self.assertLessEqual(len(scorer.scans), 26)
                feed(scorer, 8)
                self.assertEqual([t for t, _ in scorer.tick(107.9)], [104.0])


class LongLieTest(unittest.TestCase):
    def test_alarm_once_after_seconds_on_the_floor(self):
        scorer = MlScorer(MlModel(spec()), alarm_after=10)
        feed(scorer, 30)
        scorer.tick(129.9)
        # on the floor from the third window (ends 104 s); alarm at 114 s, once per episode
        self.assertEqual([(round(a, 6), round(b, 6)) for a, b in scorer.take_long_lie()], [(114.0, 104.0)])
        self.assertEqual(scorer.take_long_lie(), [])
        snap = scorer.snapshot(129.9)
        self.assertTrue(snap["on_floor"] and snap["long_lie"])
        self.assertAlmostEqual(snap["floor_seconds"], 25.9)

    def test_getting_up_ends_the_episode_before_the_alarm(self):
        scorer = MlScorer(MlModel(spec()), alarm_after=10)
        feed(scorer, 30, extent=lambda t: 1.0 if t < 110 else 0.4)
        scorer.tick(129.9)
        self.assertEqual(scorer.long_lie_events, [])
        snap = scorer.snapshot(129.9)
        self.assertFalse(snap["on_floor"])
        self.assertIsNone(snap["floor_seconds"])

    def test_one_low_window_does_not_restart_the_countdown(self):
        scorer = MlScorer(MlModel(spec()), alarm_after=10, keep_history=True)
        feed(scorer, 30, extent=lambda t: 0.4 if 110.0 <= t < 111.2 else 1.0)
        scorer.tick(129.9)
        low = [index for index, _, p in scorer.history if p is not None and p < 0.5]
        self.assertEqual(low, [10])
        self.assertEqual([round(a, 6) for a, _ in scorer.long_lie_events], [114.0])

    def test_wearable_gap_does_not_restart_the_countdown(self):
        scorer = MlScorer(MlModel(spec()), alarm_after=10)
        feed(scorer, 30, wearable_gap=(108.2, 108.6))
        scorer.tick(129.9)
        self.assertEqual([round(b, 6) for _, b in scorer.long_lie_events], [104.0])

    def test_shadow_mode_never_raises_a_long_lie(self):
        scorer = MlScorer(MlModel(spec()))
        feed(scorer, 30)
        scorer.tick(129.9)
        self.assertEqual(scorer.take_long_lie(), [])
        self.assertIsNone(scorer.snapshot(129.9)["alarm_after"])

    def test_rejects_invalid_delay(self):
        for delay in (0, -1, math.nan, math.inf, True, "15"):
            with self.subTest(delay=delay), self.assertRaises(ValueError):
                MlScorer(MlModel(spec()), alarm_after=delay)


class IntegrationTest(unittest.TestCase):
    def test_invalid_lidar_cannot_poison_ml_timestamps(self):
        for timestamp in (1000010.0, math.nan, math.inf, -1.0, 8.0, True):
            with self.subTest(timestamp=timestamp):
                scorer = MlScorer(MlModel(spec()))
                inputs = LiveInputs(scorer)
                inputs.wearable(b"0,0,0,9.81,0,0", ("nano", 5005), 10.0)
                inputs.lidar(json.dumps({"t_monotonic_s": timestamp, "cluster_present": True,
                                         "lidar_hint": False, "cluster_extent_m": 1.0,
                                         "cluster_still_s": 0.0}), 10.0)
                self.assertIsNone(scorer.first_scan)
                self.assertEqual(scorer.scans, [])
                inputs.lidar(json.dumps({"t_monotonic_s": 10.0, "cluster_present": True,
                                         "lidar_hint": False, "cluster_extent_m": 1.0,
                                         "cluster_still_s": 0.0}), 10.0)
                self.assertEqual(scorer.origin, 10.0)
                self.assertEqual(scorer.scans, [(10.0, 1.0, 0.0)])

    def test_live_inputs_forward_valid_samples_only(self):
        scorer = MlScorer(MlModel(spec()))
        inputs = LiveInputs(scorer)
        inputs.wearable(b"1000,0.0,0.0,9.8,0,0", ("nano", 5005), 10.0)
        inputs.wearable(b"1020,0.0,0.0,9.8,1,0", ("nano", 5005), 10.02)
        inputs.lidar(json.dumps({"t_monotonic_s": 10.0, "cluster_present": True, "lidar_hint": False,
                                 "cluster_extent_m": 0.5, "cluster_still_s": 0.0}), 10.05)
        self.assertEqual(len(scorer.wearable_samples), 1)
        self.assertEqual(scorer.scans, [(10.0, 0.5, 0.0)])

    def test_dashboard_status_carries_ml_snapshot(self):
        dashboard = Dashboard()
        inputs = LiveInputs()
        dashboard.publish(inputs.fusion, 5.0, None, {"probability": 0.3})
        self.assertEqual(dashboard.ml, {"probability": 0.3})
        dashboard.publish(inputs.fusion, 5.0, None)
        self.assertIsNone(dashboard.ml)


if __name__ == "__main__":
    unittest.main()
