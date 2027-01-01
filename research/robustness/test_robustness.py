import unittest
import numpy as np
from run_robustness import perturb, measures, starts
class TestStressTest(unittest.TestCase):
    def test_perturbations_do_not_modify_input_or_other_channels(self):
        x=np.arange(4*2*3*4,dtype=np.float32).reshape(4,2,3,4)
        original=x.copy()
        for name, target in (("no_flair_zero",0),("no_t1ce_zero",2)):
            changed=perturb(x,name)
            np.testing.assert_array_equal(changed[target],0)
            for c in set(range(4))-{target}:
                np.testing.assert_array_equal(changed[c],x[c])
        copied=perturb(x,"no_flair_copy_t2")
        np.testing.assert_array_equal(copied[0],x[3])
        np.testing.assert_array_equal(copied[1:],x[1:])
        np.testing.assert_array_equal(perturb(x,"complete_control"),x)
        np.testing.assert_array_equal(x,original)
        with self.assertRaises(ValueError):
            perturb(x,"undeclared")
    def test_known_dice_and_empty(self):
        p=np.array([1,0,1,0],dtype=bool); t=np.array([1,1,0,0],dtype=bool)
        m=measures(p,t);self.assertEqual(m["dice"],0.5)
        self.assertEqual(m["false_negative_voxels"],1);self.assertEqual(m["false_positive_voxels"],1)
        self.assertEqual(m["voxel_recall"],0.5);self.assertEqual(m["precision"],0.5)
        m=measures(np.zeros_like(p),t);self.assertEqual(m["dice"],0.0)
        self.assertIsNone(m["precision"]);self.assertEqual(m["voxel_recall"],0.0)
        with self.assertRaises(ValueError):
            measures(p,t[:2])
    def test_sliding_coverage(self):
        for n in [160,161,180,240,321]:
            cover=np.zeros(n,np.uint8)
            for s in starts(n):cover[s:s+160]+=1
            self.assertTrue((cover>0).all())
        with self.assertRaises(ValueError):starts(159)
if __name__=="__main__":unittest.main()
