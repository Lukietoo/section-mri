import unittest
from build_grouped_manifest import build
class TestGrouped(unittest.TestCase):
    split={"train":["T1","T2"],"val":["V1"],"test":["E1","E2"]}
    comps=[{"component_id":"E1","case_ids":["E1","T1"],"size":2,"partitions":["train","test"]},
           {"component_id":"V1","case_ids":["V1","T2"],"size":2,"partitions":["train","val"]},
           {"component_id":"E2","case_ids":["E2"],"size":1,"partitions":["test"]}]
    def test_prioritizes_existing_test_then_val(self):
        keep,rows=build(self.split,self.comps,{"T1"})
        self.assertEqual(keep,{"test":["E1","E2"],"val":["V1"],"train":[]})
        self.assertEqual(rows[0]["prior_project_exposure_ids"],["T1"])
    def test_missing_component_rejected(self):
        with self.assertRaisesRegex(ValueError,"Incomplete"):build(self.split,self.comps[:-1],set())
    def test_duplicate_component_rejected(self):
        with self.assertRaisesRegex(ValueError,"duplicate"):build(self.split,self.comps+[self.comps[0]],set())
    def test_incorrect_partition_rejected(self):
        invalid=[dict(self.comps[0],partitions=["test"]),*self.comps[1:]]
        with self.assertRaisesRegex(ValueError,"partition"):build(self.split,invalid,set())
if __name__=="__main__":unittest.main()
