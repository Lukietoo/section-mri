from pathlib import Path
import json,unittest
from run_all import planned_jobs
class TestOrchestration(unittest.TestCase):
    def test_locked_order_and_optional_scope(self):
        protocol=json.loads(Path("protocol.json").read_text())
        primary=planned_jobs(protocol,True);full=planned_jobs(protocol,False)
        self.assertEqual(len(primary),25);self.assertEqual(len(full),29)
        self.assertEqual(full[0],("BRATS_267","complete_control"))
        self.assertEqual(primary,full[:25])
        self.assertEqual(len(set(full)),29)
        self.assertEqual([c for c,k in full[25:]],protocol["exploratory_cases"])
if __name__=="__main__":unittest.main()
