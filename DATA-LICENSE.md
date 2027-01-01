# Data and model notices

All bundled display MRI voxels, dataset annotations, pretrained model-derived segmentation masks and the media derived from them are licensed under **Creative Commons Attribution–ShareAlike 4.0 International (CC BY-SA 4.0)**: https://creativecommons.org/licenses/by-sa/4.0/.

- Original dataset: Medical Segmentation Decathlon, Task01 BrainTumour (BraTS 2016/2017). Authors credited in README-SOURCE.md. Official source: https://medicaldecathlon.com/ and https://medicaldecathlon.com/dataaws/.
- Original samples mirrored by Mohammad Sakib Hossain at pinned revision https://huggingface.co/MohammadSakibHossain/brain-tumor-segmentation-mlops/tree/a2759f030872aabc250ec6c6d6c0f7e7f0feee1d . Pretrained SegResNet weights from the same CC BY-SA 4.0 release. Model architecture credited to Andriy Myronenko (2018).
- Adaptations: crop empty borders preserving all labeled/predicted foreground; scale MRI sequence intensities to 8-bit display; convert dataset annotations to binary whole-tumor masks; run the separately obtained pretrained model to create binary prediction masks; visualize reference and predicted masks with color. All demos and screenshots show these adapted research images, including the missing-sequence comparison using separately recorded masks.
- Raw source NIfTI data and model weights are not committed. The scripts retrieve the public data from the pinned release / official archive. No patient identifiers or new patient information are included.

The licenses apply to the respective third-party materials and data derivatives. No additional licensing grant is made for original project code by this notice. See README-SOURCE.md and README-MODEL.md for complete source attributions, checksums and citations.
