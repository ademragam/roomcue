import unittest

from fusion import AccelerationTrigger, Fusion, GRAVITY, MotionEvent


class FusionTests(unittest.TestCase):
    def pending_fusion(self):
        fusion = Fusion()
        self.assertTrue(fusion.wearable(10, 10))
        self.assertIsNone(fusion.lidar(10, True, False, 10))
        fusion.motion_event(MotionEvent(10, 250), 10)
        return fusion

    def test_motion_needs_a_low_sample_and_rearms_after_reset(self):
        trigger = AccelerationTrigger()
        high = (0, 0, 4 * GRAVITY)
        low = (0, 0, GRAVITY)
        self.assertIsNone(trigger.sample(10, 250, high))
        self.assertIsNone(trigger.sample(10.1, 350, low))
        self.assertEqual(trigger.sample(10.2, 450, high), MotionEvent(10.2, 450))
        self.assertIsNone(trigger.sample(10.3, 550, high))
        trigger.reset()
        self.assertIsNone(trigger.sample(10.4, 650, high))

    def test_matching_cue_emits_once(self):
        fusion = self.pending_fusion()
        result = fusion.lidar(10.2, True, True, 10.2)
        self.assertEqual(result, {
            "status": "Sturzverdacht", "t_monotonic_s": 10.2,
            "motion_t_monotonic_s": 10, "nano_t_ms": 250,
        })
        self.assertIsNone(fusion.lidar(10.3, True, True, 10.3))
        fusion.motion_event(MotionEvent(10, 250), 10.3)
        self.assertIsNone(fusion.lidar(10.4, True, False, 10.4))
        self.assertIsNone(fusion.lidar(10.5, True, True, 10.5))

    def test_either_stale_stream_suppresses_a_cue(self):
        for stale in ("wearable", "lidar"):
            with self.subTest(stale=stale):
                fusion = self.pending_fusion()
                if stale == "wearable":
                    fusion.lidar(10.5, True, False, 10.5)
                else:
                    fusion.wearable(10.5, 10.5)
                    fusion.wearable(11.1, 11.1)
                self.assertIsNone(fusion.lidar(11.1, True, True, 11.1))

    def test_cue_after_window_does_not_match_old_motion(self):
        fusion = self.pending_fusion()
        for i in range(1, 18):
            now = 10 + i * 0.5
            self.assertTrue(fusion.wearable(now, now))
            self.assertIsNone(fusion.lidar(now, True, i == 17, now))

    def test_an_existing_hint_and_invalidated_motion_do_not_fire(self):
        fusion = Fusion()
        fusion.wearable(10, 10)
        fusion.lidar(10, True, True, 10)
        fusion.motion_event(MotionEvent(10.1), 10.1)
        self.assertIsNone(fusion.lidar(10.2, True, True, 10.2))
        fusion = self.pending_fusion()
        fusion.invalidate("wearable")
        fusion.wearable(10.1, 10.1)
        self.assertIsNone(fusion.lidar(10.2, True, True, 10.2))

    def test_out_of_order_and_future_lidar_cues_are_rejected(self):
        fusion = self.pending_fusion()
        self.assertIsNone(fusion.lidar(9.9, True, True, 10.1))
        self.assertIsNone(fusion.lidar(10.5, True, True, 10.1))
        self.assertIsNotNone(fusion.lidar(10.2, True, True, 10.2))


if __name__ == "__main__":
    unittest.main()
