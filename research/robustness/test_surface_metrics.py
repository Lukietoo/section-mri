import unittest
import numpy as np
from surface_metrics import surface_metrics
class SurfaceTests(unittest.TestCase):
    def test_identical(self):
        a=np.zeros((8,9,10),bool);a[2:7,2:5,3:9]=True
        self.assertEqual(surface_metrics(a,a,(1,1,1)),(0.,0.))
    def test_analytic_single_voxel_anisotropic(self):
        a=np.zeros((9,9,9),bool);b=a.copy()
        a[1,2,3]=True;b[2,4,3]=True
        expected=np.hypot(2,6)
        self.assertAlmostEqual(surface_metrics(a,b,(2,3,1))[0],expected)
        self.assertAlmostEqual(surface_metrics(a,b,(2,3,1))[1],expected)
        self.assertEqual(surface_metrics(a,b,(2,3,1)),surface_metrics(b,a,(2,3,1)))
    def test_empty_remains_undefined(self):
        a=np.zeros((8,8,8),bool);b=a.copy();b[2,2,2]=True
        self.assertEqual(surface_metrics(a,b,(1,1,1)),(None,None))
    def test_edge_touching(self):
        a=np.zeros((8,8,8),bool);b=a.copy();a[0,0,0]=True;b[0,0,1]=True
        self.assertEqual(surface_metrics(a,b,(1,1,1)),(1.,1.))
    def test_invalid_spacing(self):
        a=np.zeros((3,3,3),bool)
        with self.assertRaises(ValueError):surface_metrics(a,a,(1,0,1))
if __name__=='__main__':unittest.main()
