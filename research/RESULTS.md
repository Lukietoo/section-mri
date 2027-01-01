# Section — extended research evaluation

Whole-tumor segmentation with a pretrained, fixed SegResNet ONNX model. The viewer displays the predictions on the existing four-case gallery. The following cohort is **not** published as a viewer gallery; it enumerates every eligible case after fixed exclusions.

## Selection and data integrity

Enumerate ALL 56 eligible cases in the exact previously defined sampling frame: declared test IDs minus all publisher sample/gallery IDs and known repeated scan IDs BRATS_001–020/275–294. Initial twelve were predeclared hash-ranked subset; this is an explicit extension to every eligible remaining case, not a search for better scores. The frozen model, threshold and exclusion rule remain unchanged. No cases omitted or substituted. Same-dataset publisher split, not external validation.

Selected 56 of 56 eligible declared test IDs after removing published examples and known duplicate ranges. Acquired exact image and reference members from the official MSD tar using ETag-pinned HTTP Range requests; no whole-archive download. Each image’s four canonical voxel fingerprints must match the publisher’s split records. The evaluated model digest matches its published manifest. The publisher’s architecture comparison used its test set, and exact fingerprints cannot establish patient-level identity across all scans. This is same-dataset research evidence, not pristine external validation.

Data: Medical Segmentation Decathlon Task01 BrainTumour (BraTS 2016/2017), Simpson et al., Antonelli et al.; CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/). Official archive: https://msd-for-monai.s3-us-west-2.amazonaws.com/Task01_BrainTumour.tar. Duplicate caution: https://huggingface.co/MIC-DKFZ/nnUNet_msd-braintumour. Model attribution and source: Mohammad Sakib Hossain, pinned release a2759f0, https://huggingface.co/MohammadSakibHossain/brain-tumor-segmentation-mlops/tree/a2759f030872aabc250ec6c6d6c0f7e7f0feee1d.

## Results

Completed 56 of 56 fixed cases. Failed or pending cases are listed explicitly; no replacements or threshold tuning.

| Case | Reference voxels | Predicted voxels | Missed voxels | Extra voxels | Dice | Status |
|---|---:|---:|---:|---:|---:|---|
| BRATS_267 | 80,434 | 79,330 | 3,389 | 2,285 | 0.9645 | Complete |
| BRATS_229 | 166,825 | 147,572 | 20,769 | 1,516 | 0.9291 | Complete |
| BRATS_228 | 117,088 | 106,051 | 18,613 | 7,576 | 0.8826 | Complete |
| BRATS_089 | 182,336 | 166,163 | 17,007 | 834 | 0.9488 | Complete |
| BRATS_191 | 183,470 | 179,897 | 8,350 | 4,777 | 0.9639 | Complete |
| BRATS_093 | 175,707 | 180,861 | 7,314 | 12,468 | 0.9445 | Complete |
| BRATS_464 | 91,560 | 98,317 | 1,804 | 8,561 | 0.9454 | Complete |
| BRATS_157 | 176,753 | 137,038 | 46,682 | 6,967 | 0.8290 | Complete |
| BRATS_197 | 113,287 | 90,042 | 33,978 | 10,733 | 0.7801 | Complete |
| BRATS_218 | 138,799 | 94,713 | 47,468 | 3,382 | 0.7822 | Complete |
| BRATS_327 | 122,656 | 126,142 | 5,500 | 8,986 | 0.9418 | Complete |
| BRATS_264 | 25,060 | 32,231 | 871 | 8,042 | 0.8444 | Complete |
| BRATS_211 | 58,270 | 52,616 | 8,621 | 2,967 | 0.8955 | Complete |
| BRATS_046 | 116,161 | 112,212 | 8,148 | 4,199 | 0.9459 | Complete |
| BRATS_038 | 150,934 | 151,231 | 6,597 | 6,894 | 0.9554 | Complete |
| BRATS_146 | 85,920 | 81,484 | 6,335 | 1,899 | 0.9508 | Complete |
| BRATS_318 | 95,627 | 97,211 | 10,634 | 12,218 | 0.8815 | Complete |
| BRATS_142 | 166,175 | 157,548 | 11,132 | 2,505 | 0.9579 | Complete |
| BRATS_461 | 148,030 | 147,573 | 5,709 | 5,252 | 0.9629 | Complete |
| BRATS_234 | 103,193 | 104,165 | 3,062 | 4,034 | 0.9658 | Complete |
| BRATS_208 | 66,754 | 66,265 | 4,518 | 4,029 | 0.9357 | Complete |
| BRATS_202 | 215,492 | 207,177 | 11,974 | 3,659 | 0.9630 | Complete |
| BRATS_366 | 89,189 | 122,574 | 7,997 | 41,382 | 0.7668 | Complete |
| BRATS_042 | 32,572 | 29,344 | 4,824 | 1,596 | 0.8963 | Complete |
| BRATS_183 | 16,647 | 22,681 | 562 | 6,596 | 0.8180 | Complete |
| BRATS_193 | 71,299 | 86,529 | 1,522 | 16,752 | 0.8842 | Complete |
| BRATS_090 | 105,366 | 107,839 | 14,375 | 16,848 | 0.8536 | Complete |
| BRATS_060 | 149,255 | 132,224 | 22,728 | 5,697 | 0.8990 | Complete |
| BRATS_054 | 127,461 | 117,047 | 12,324 | 1,910 | 0.9418 | Complete |
| BRATS_180 | 72,691 | 69,615 | 8,497 | 5,421 | 0.9022 | Complete |
| BRATS_022 | 248,231 | 235,068 | 19,395 | 6,232 | 0.9470 | Complete |
| BRATS_384 | 73,827 | 87,789 | 1,807 | 15,769 | 0.8912 | Complete |
| BRATS_370 | 42,204 | 43,843 | 3,895 | 5,534 | 0.8904 | Complete |
| BRATS_097 | 153,175 | 147,105 | 9,721 | 3,651 | 0.9555 | Complete |
| BRATS_171 | 20,595 | 21,238 | 1,089 | 1,732 | 0.9326 | Complete |
| BRATS_250 | 166,621 | 162,644 | 15,643 | 11,666 | 0.9171 | Complete |
| BRATS_355 | 20,876 | 23,363 | 1,416 | 3,903 | 0.8798 | Complete |
| BRATS_476 | 74,986 | 79,331 | 856 | 5,201 | 0.9607 | Complete |
| BRATS_163 | 78,353 | 74,660 | 5,576 | 1,883 | 0.9513 | Complete |
| BRATS_247 | 73,992 | 63,343 | 12,455 | 1,806 | 0.8962 | Complete |
| BRATS_224 | 21,365 | 15,315 | 6,612 | 562 | 0.8044 | Complete |
| BRATS_144 | 51,296 | 47,411 | 5,189 | 1,304 | 0.9342 | Complete |
| BRATS_101 | 83,568 | 69,808 | 19,765 | 6,005 | 0.8320 | Complete |
| BRATS_110 | 87,753 | 83,415 | 6,254 | 1,916 | 0.9523 | Complete |
| BRATS_128 | 20,866 | 22,276 | 693 | 2,103 | 0.9352 | Complete |
| BRATS_130 | 56,136 | 51,196 | 7,146 | 2,206 | 0.9129 | Complete |
| BRATS_145 | 102,055 | 99,213 | 5,847 | 3,005 | 0.9560 | Complete |
| BRATS_425 | 60,356 | 56,844 | 4,837 | 1,325 | 0.9474 | Complete |
| BRATS_185 | 31,817 | 31,205 | 3,364 | 2,752 | 0.9030 | Complete |
| BRATS_395 | 66,802 | 72,318 | 1,516 | 7,032 | 0.9386 | Complete |
| BRATS_301 | 39,772 | 44,865 | 1,748 | 6,841 | 0.8985 | Complete |
| BRATS_181 | 225,258 | 219,189 | 12,267 | 6,198 | 0.9585 | Complete |
| BRATS_239 | 166,906 | 172,609 | 9,100 | 14,803 | 0.9296 | Complete |
| BRATS_051 | 111,078 | 103,287 | 9,020 | 1,229 | 0.9522 | Complete |
| BRATS_164 | 73,590 | 76,475 | 2,362 | 5,247 | 0.9493 | Complete |
| BRATS_121 | 43,731 | 39,219 | 6,768 | 2,256 | 0.8912 | Complete |

**Mean Dice: 0.9116 across all 56 additional cases**, median 0.9334, range 0.7668–0.9658.

Dice measures predicted-vs-reference voxel overlap on known positive glioma scans, not accuracy of detecting tumors across patients. There is no tumor-negative cohort, no clinical deployment, no clinical sensitivity/specificity estimate, and no external-site validation. User-specific data is not collected. The application is a research viewer, not a medical device.

## Reproduce

Use the pinned inputs and original release weights, the scripts and official tar index included in this evidence bundle. See EXTENDED-PLAN.md and README-EVALUATION.md; source scans and label bytes remain available from the official release. The raw prediction mask SHA and per-case execution logs are preserved.

## Integrity and runtime check

All 56 model jobs completed; every predicted-mask SHA matched the saved NIfTI and the 112 image/label digests matched the official tar member acquisition record. All 224 canonical modality fingerprints matched the publisher's declared test records, no matching same-sequence fingerprint in its train/validation set; known intensity-scaled duplicate ranges were excluded.

The single-thread CPU runs processed 104 windows and took 42.5 minutes of measured inference across the 56 cases (including the reused original 12); not a benchmark of another machine or in-browser inference. Four curated viewer examples were evaluated separately (mean Dice 0.9215); the first fixed 12 non-demo cases yielded 0.8964 and are included, not counted twice. 3 of 56 cases had Dice below 0.8. The report is based on all cases with no exclusions after inference.

## Portfolio-ready description

Built an offline volumetric MRI research viewer with synchronized tri-planar navigation and four scan sequences; reproduced pretrained SegResNet ONNX inference across 56 public non-demo studies, measuring mean whole-tumor Dice 0.912 and verifying data integrity, orientation, and actual browser workflows.
