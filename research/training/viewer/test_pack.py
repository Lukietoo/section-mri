import tempfile,unittest
from pathlib import Path
import numpy as np
from build import load_mask,sha
class MaskPacking(unittest.TestCase):
    def test_full_native_counts_including_reference_outside_crop(self):
        reference=np.zeros((5,6,7),bool);reference[1,2,3]=1;reference[4,5,6]=1
        crop=np.zeros((2,3,4),bool);crop[0,0,0]=1;crop[1,2,3]=1
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'mask.npz'
            np.savez_compressed(p,shape=crop.shape,packed=np.packbits(crop.reshape(-1)),box=np.array([[1,3],[2,5],[3,7]]),source_geometry=reference.shape)
            row={'mask_sha256':sha(p),'prediction_voxels':2,'reference_voxels':2,'overlap_voxels':1,'dice':.5}
            result=load_mask(p,row,reference)
            self.assertEqual(int(result.sum()),2);self.assertTrue(result[1,2,3]);self.assertFalse(result[4,5,6])
            row['reference_voxels']=1
            with self.assertRaisesRegex(ValueError,'counts'):load_mask(p,row,reference)
    def test_digest_mismatch(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/'bad.npz';p.write_bytes(b'bad')
            with self.assertRaisesRegex(ValueError,'checksum'):load_mask(p,{'mask_sha256':'bad'},np.zeros((2,2,2),bool))
if __name__=='__main__':unittest.main()
