# MRI dataset provenance and license

The sample in Section is a real, de-identified, skull-stripped glioma MRI from the **Medical Segmentation Decathlon (MSD), Task01_BrainTumour / BRATS_075**. This is an annotated MSD training-set case, not a clinical diagnosis or an independent validation case. No patient identifiers are included. The source dataset was derived from BraTS 2016 and 2017; scans were co-registered, resampled to 1 mm isotropic and skull stripped before publication. Original MRI and labels were acquired from the pinned licensed sample mirror, not constructed or generated.

**Dataset and these display adaptations: Creative Commons Attribution–ShareAlike 4.0 International (CC BY-SA 4.0)**, https://creativecommons.org/licenses/by-sa/4.0/. When sharing the derived image/mask data, retain this attribution and license, and indicate any further changes. The original authors explicitly allow reuse and redistribution: https://medicaldecathlon.com/index.html#data and the article's data availability statement https://doi.org/10.1038/s41467-022-30695-9. See https://registry.opendata.aws/msd/ (accessed 2026-12-31). The official Task01 dataset.json within the archive https://msd-for-monai.s3-us-west-2.amazonaws.com/Task01_BrainTumour.tar was independently inspected using a byte-range GET (1536–47766); it explicitly declares CC-BY-SA 4.0, four modalities in FLAIR/T1w/t1gd/T2w order, and labels 0 background, 1 edema, 2 non-enhancing tumor, 3 enhancing tumor. The official archive is 7.6 GB; rather than retrieving that entire object, this project acquired the two original NIfTI files from the sample mirror below. The mirror states that files are unchanged except the segmentation filename. The source bytes were verified by SHA-256, geometry, values and consistency, but were not independently compared byte-for-byte against each individual member of the large original archive.

- Source case/mirror: https://huggingface.co/MohammadSakibHossain/brain-tumor-segmentation-mlops/tree/a2759f030872aabc250ec6c6d6c0f7e7f0feee1d/samples
- Mirror's samples license statement: https://huggingface.co/MohammadSakibHossain/brain-tumor-segmentation-mlops/blob/a2759f030872aabc250ec6c6d6c0f7e7f0feee1d/samples/README.md
- `BRATS_075.nii.gz`: 11,069,494 bytes; SHA-256 c7d9af18283a3e9b7c34c27d946f3fcc9e63190e07ab66bc3d1240aaa73281dc
- `BRATS_075_seg.nii.gz`: 38,959 bytes; SHA-256 dc18b23c38afeee634548e6c6dfab9d6991d2b47476a1248e5a836f3350d278d

## Display adaptation

The source shape is 240×240×155×4, and reference segmentation shape is 240×240×155. Both have identical identity affines, RAS axis order, and spatial 1 mm isotropic spacing. No interpolation, registration, or resampling was added. The shared foreground bounding box (including six voxels of available padding, and all foreground of each modality and the annotation) crops coordinates [41,18,0] inclusive through [195,206,139] exclusive. This produces a 154×188×139 grid. Positive intensities per sequence are scaled to 8-bit display using its 99.5th positive percentile (1448, 1301, 1283, 1222), clipped and rounded; no clinical intensity units are implied. Reference mask combines source labels 1–3 to binary whole annotated lesion (including edema, not just tumor tissue). The source count is 126,609 foreground voxels and exactly that many are preserved in the display crop. The initial focus is an actual annotated voxel [110,70,67] within the display crop. The gzip binary contains one 8-bit array per modality plus one 8-bit reference array, all serialized x-fastest. The pack was decompressed and verified to recover the exact binary source mask in the cropped native geometry. Source scan and mask SHA hashes are asserted by `preprocess.py` before generating the display derivative. The visualization is an educational research demonstration, not suitable for diagnostic interpretation, clinical evaluation, or interpreting new patient data.

## Reproduce the sample payload

Obtain the original two pinned source files (the source files are not required to view the offline HTML):

```bash
curl -fL -o BRATS_075.nii.gz 'https://huggingface.co/MohammadSakibHossain/brain-tumor-segmentation-mlops/resolve/a2759f030872aabc250ec6c6d6c0f7e7f0feee1d/samples/BRATS_075.nii.gz'
curl -fL -o BRATS_075_seg.nii.gz 'https://huggingface.co/MohammadSakibHossain/brain-tumor-segmentation-mlops/resolve/a2759f030872aabc250ec6c6d6c0f7e7f0feee1d/samples/BRATS_075_seg.nii.gz'
python -m pip install numpy==2.3.5 nibabel==5.5.0
python preprocess.py
```

## Citation

Simpson, A. L., et al. (2019). *A large annotated medical image dataset for the development and evaluation of segmentation algorithms*. https://arxiv.org/abs/1902.09063

Antonelli, M., Reinke, A., Bakas, S., et al. (2022). *The Medical Segmentation Decathlon*. Nature Communications 13, 4128. https://doi.org/10.1038/s41467-022-30695-9

MRI data in Medical Segmentation Decathlon was accessed from https://registry.opendata.aws/msd/ on 2026-12-31; data credit to MSD and BraTS contributors, and sample mirroring credit to MohammadSakibHossain.
