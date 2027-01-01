import unittest
from summarize import paired_summary
class TestPairedSummary(unittest.TestCase):
    def test_incomplete_or_failed_omits_mean(self):
        self.assertIsNone(paired_summary([],2))
        self.assertIsNone(paired_summary([{"status":"failed"}],1))
    def test_paired_stats_and_repeatability(self):
        rows=[dict(status="complete",dice=.7,baseline_dice=.9,predicted_voxels=10,inference_seconds=2),
              dict(status="complete",dice=.9,baseline_dice=.8,predicted_voxels=10,inference_seconds=4)]
        a=paired_summary(rows,2);b=paired_summary(rows,2)
        self.assertEqual(a,b);self.assertAlmostEqual(a["mean_delta"],-.05)
        self.assertAlmostEqual(a["same_cohort_baseline_mean"],.85)
        self.assertEqual(a["cases_lower"],1);self.assertEqual(a["cases_higher"],1)
        self.assertAlmostEqual(a["paired_bootstrap_95pct"][0],-.2)
        self.assertAlmostEqual(a["paired_bootstrap_95pct"][1],.1)
if __name__=="__main__":unittest.main()
