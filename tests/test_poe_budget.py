import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from poe_budget import Device, evaluate, load_devices, max_additional


class PoeBudgetTests(unittest.TestCase):
    def test_total_and_ok_status(self):
        devices = [Device("camera", 10, 4), Device("ap", 15, 2)]
        result = evaluate(devices, budget_watts=100)
        self.assertEqual(result["total_watts"], 70)
        self.assertEqual(result["status"], "OK")
        self.assertEqual(result["headroom_watts"], 30)

    def test_over_budget(self):
        result = evaluate([Device("ptz", 25, 6)], budget_watts=120)
        self.assertEqual(result["status"], "OVER BUDGET")
        self.assertLess(result["headroom_watts"], 0)

    def test_tight_inside_reserve(self):
        # 95 W on a 100 W budget with 10% reserve: fits, but eats the reserve.
        result = evaluate([Device("camera", 9.5, 10)], budget_watts=100)
        self.assertEqual(result["status"], "TIGHT (inside reserve)")

    def test_class_warning_when_watts_exceed_class(self):
        result = evaluate([Device("ptz", 22, 1, "af")], budget_watts=100)
        self.assertEqual(len(result["warnings"]), 1)
        self.assertIn("exceeds af", result["warnings"][0])

    def test_no_warning_within_class(self):
        result = evaluate([Device("ptz", 22, 1, "at")], budget_watts=100)
        self.assertEqual(result["warnings"], [])

    def test_max_additional(self):
        self.assertEqual(max_additional(30, 9.5), 3)
        self.assertEqual(max_additional(0, 9.5), 0)
        self.assertEqual(max_additional(-5, 9.5), 0)

    def test_load_devices_csv(self):
        with tempfile.NamedTemporaryFile(
            "w", suffix=".csv", delete=False, encoding="utf-8"
        ) as handle:
            handle.write("name,watts,quantity,poe_class\ncamera,9.5,2,af\n")
            path = handle.name
        try:
            devices = load_devices(path)
        finally:
            os.unlink(path)
        self.assertEqual(len(devices), 1)
        self.assertEqual(devices[0].total_watts, 19.0)

    def test_invalid_budget_rejected(self):
        with self.assertRaises(ValueError):
            evaluate([Device("camera", 10)], budget_watts=0)


if __name__ == "__main__":
    unittest.main()
