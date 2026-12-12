"""Timing and profile validation independent of the Windows runtime."""
import unittest
from probes.summarize_jit import PROFILES, summarize


class JitTests(unittest.TestCase):
    def setUp(self):
        rows = []
        for i in range(5):
            for profile in PROFILES[i:] + PROFILES[:i]:
                cfg = dict(jitDisabled=int(profile == "off"), flagLocals=int(profile in ("both", "flags")),
                           x87Locals=int(profile in ("both", "x87")))
                rows.append(dict(profile=profile, cfg=cfg, compiled=0 if profile == "off" else 7,
                                 after={"wasm": {"guestRamMB": 1024}}, warm=[4]*4,
                                 host=[[90, 11, 12, 1, 2, 3, 4, 5, 6, 99] for _ in range(4)]))
        self.data = dict(trials=rows, modes=["integer", "select", "memory", "float"])

    def test_guest_clock_not_needed(self):
        stats = summarize(self.data)
        self.assertEqual(stats["flags"]["firstUs"], [90]*4)
        self.assertEqual(stats["flags"]["warmUs"], [4]*4)

    def test_configuration_drift(self):
        self.data["trials"][2]["cfg"]["x87Locals"] = 0
        with self.assertRaises(ValueError):
            summarize(self.data)

    def test_missing_host_marker(self):
        self.data["trials"][12]["host"][0].pop()
        with self.assertRaises(ValueError):
            summarize(self.data)

    def test_order(self):
        self.data["trials"].reverse()
        with self.assertRaises(ValueError):
            summarize(self.data)
