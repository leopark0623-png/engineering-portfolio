import json
import subprocess
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from model import Config, simulate

class ControllerTests(unittest.TestCase):
    def test_normal_reaches_run(self):
        result,_=simulate("normal")
        self.assertEqual(result["final_state"],"RUN")
        self.assertEqual(result["fault"],"NONE")
        self.assertGreater(result["main_close_ms"],200)
    def test_open_resistor_times_out(self):
        self.assertEqual(simulate("open_resistor")[0]["fault"],"PRECHARGE_TIMEOUT")
    def test_short_is_overcurrent(self):
        result,_=simulate("shorted_bus")
        self.assertEqual(result["fault"],"OVERCURRENT")
        self.assertEqual(result["peak_current_a"],8.0)
    def test_welded_main_detected_before_command(self):
        result,_=simulate("welded_main")
        self.assertEqual(result["fault"],"WELDED_CONTACTOR")
        self.assertEqual(result["trip_ms"],0)
    def test_sensor_stuck_never_closes_main(self):
        result,_=simulate("sensor_stuck")
        self.assertEqual(result["fault"],"PRECHARGE_TIMEOUT")
        self.assertEqual(result["main_close_ms"],-1)
    def test_invalid_scenario_rejected(self):
        with self.assertRaises(ValueError): simulate("unknown")
    def test_invalid_ratio_rejected(self):
        with self.assertRaises(ValueError): simulate("normal",Config(ready_ratio=1.2))
    def test_trace_is_reproducible(self):
        self.assertEqual(simulate("normal"),simulate("normal"))

class ArtifactTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        subprocess.run([sys.executable,str(ROOT/"verify.py")],cwd=ROOT,check=True,capture_output=True,text=True)
    def test_all_scenarios_cross_checked(self):
        r=json.loads((ROOT/"examples"/"summary.json").read_text())
        self.assertEqual(r["scenarios"],5); self.assertEqual(r["cross_model_mismatches"],0)
    def test_four_fault_scenarios_detected(self):
        self.assertEqual(json.loads((ROOT/"examples"/"summary.json").read_text())["faults_detected"],4)
    def test_examples_are_labeled_synthetic(self):
        self.assertIn("synthetic",json.loads((ROOT/"examples"/"summary.json").read_text())["data_kind"])

if __name__=="__main__": unittest.main()
