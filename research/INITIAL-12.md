# Section — extended research evaluation

Whole-tumor segmentation with a pretrained, fixed SegResNet ONNX model. The viewer displays the predictions on the existing four-case gallery. The following additional cohort is **not** published as a viewer gallery and was selected before inference.

## Selection and data integrity

Exclude all published sample/gallery case IDs and reported duplicate scans BRATS_001–020/275–294; hash-sort remaining declared test case IDs using SHA-256 of Section-holdout-v1|ID; take first 12. Fixed before viewing any of the additional scans or calculating metrics. No substitutions, no threshold tuning. Same-dataset research benchmark; not external validation or clinical detection.

Selected 12 of 56 eligible declared test IDs after removing published examples and known duplicate ranges. Acquired exact image and reference members from the official MSD tar using ETag-pinned HTTP Range requests; no whole-archive download. Each image’s four canonical voxel fingerprints must match the publisher’s split records. The evaluated model digest matches its published manifest. The publisher’s architecture comparison used its test set, and exact fingerprints cannot establish patient-level identity across all scans. This is same-dataset research evidence, not pristine external validation.

Data: Medical Segmentation Decathlon Task01 BrainTumour (BraTS 2016/2017), Simpson et al., Antonelli et al.; CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/). Official archive: https://msd-for-monai.s3-us-west-2.amazonaws.com/Task01_BrainTumour.tar. Duplicate caution: https://huggingface.co/MIC-DKFZ/nnUNet_msd-braintumour. Model attribution and source: Mohammad Sakib Hossain, pinned release a2759f0, https://huggingface.co/MohammadSakibHossain/brain-tumor-segmentation-mlops/tree/a2759f030872aabc250ec6c6d6c0f7e7f0feee1d.

## Results

Completed 12 of 12 predeclared cases. Failed or pending cases are listed explicitly; no replacements or threshold tuning.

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

**Mean Dice: 0.8964 across all 12 additional cases**, median 0.9354, range 0.7801–0.9645.

Dice measures predicted-vs-reference voxel overlap on known positive glioma scans, not accuracy of detecting tumors across patients. There is no tumor-negative cohort, no clinical deployment, no clinical sensitivity/specificity estimate, and no external-site validation. User-specific data is not collected. The application is a research viewer, not a medical device.

## Reproduce

Use the pinned inputs and original release weights, the scripts and official tar index included in this evidence bundle. See EXTENDED-PLAN.md and README-EVALUATION.md; source scans and label bytes remain available from the official release. The raw prediction mask SHA and per-case execution logs are preserved.
