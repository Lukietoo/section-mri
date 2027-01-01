# Independent model prediction (research demonstration)
This project uses the MRI sample's reference annotation independently of the model-generated
whole-tumour mask. The latter is a new result calculated by running the publicly released
SegResNet model published by Mohammad Sakib Hossain, whose model card licenses the
models and derived data under CC BY-SA 4.0:
https://huggingface.co/MohammadSakibHossain/brain-tumor-segmentation-mlops/blob/a2759f030872aabc250ec6c6d6c0f7e7f0feee1d/README.md
Model architecture attribution: Myronenko, "3D MRI brain tumor segmentation using autoencoder regularization" (2018).
Model card and manifest describe the release; manifest SHA-256 was checked independently
against the downloaded ONNX weights. The weights are not redistributed in this archive.

## Reproduction
The original BRATS_075 4-channel MRI NIfTI and reference mask must match hashes in README-SOURCE.md.
Using a clean Python 3.12 environment:

```sh
python -m pip install numpy==2.3.5 nibabel==5.5.0 onnxruntime==1.32.0
curl -fL 'https://huggingface.co/MohammadSakibHossain/brain-tumor-segmentation-mlops/resolve/a2759f030872aabc250ec6c6d6c0f7e7f0feee1d/models/segresnet.onnx' -o segresnet.onnx
OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 python run_prediction.py BRATS_075.nii.gz segresnet.onnx prediction.nii.gz
python preprocess.py
python pack_prediction.py
python build.py
```

Inference uses the release's specified fixed 160³ window, original registered 1mm grid,
channel order FLAIR, T1, T1 with contrast, T2; per-sequence nonzero voxel z-normalization,
brain bounding-box crop, symmetric zero-padding as needed, and 50% overlapping windows.
Logits for the first output channel (whole tumour) are averaged with constant weights; a
strict positive mean-logit threshold corresponds to sigmoid(mean logit) > 0.5. Padding is
removed and the mask is mapped back into the original affine/grid before packing with the
display data. No reference annotation is read during inference. Only the display-packaging step
loads the independent annotation to verify matching geometry and compute one-case overlap.
The model's other outputs (core and enhancing) are not displayed.

A case-level Dice score is a descriptive measure of overlap, not a clinical accuracy
estimate and not evidence of performance on an external test set. The original data source
labels this as part of its training collection. The model publisher describes BRATS_075 as
part of its own held-out split; that split has not been independently audited here.
Clinical data, new scans, diagnostic claims and model validation are outside the scope
of the bundled viewer. The fixed sample is a portfolio research demonstration.

## Observed result (this release)
CPU inference, Python 3.12.16, ONNX Runtime 1.32.0, nibabel 5.5.0, NumPy 2.3.5.
Verified weight SHA-256: 5304a90200c56e269d4f072f26da43a03cf24c138c8b74a466263a2d7a8971d7.
Source MRI SHA-256: c7d9af18283a3e9b7c34c27d946f3fcc9e63190e07ab66bc3d1240aaa73281dc.
Brain dimensions after model preprocessing: 142 × 176 × 133.
Two overlapping 160³ windows completed in 104.43 seconds (single CPU thread, shared cloud).
Predicted mask: 131,623 voxels. Reference: 126,609. Intersection: 119,359.
The raw NIfTI prediction checksum was
45afac16d095734d1197f9d8a5e771ee5267385a2bd3858c1f6c9ee29f8459b6.
The generated display-grid binary prediction checksum (uncompressed x-fastest bytes)
was 89f5c1df97adb1524b33b8ac7be67610fec09db7aac421bd5d4b5e381a11e2d6.
The prediction did not lose any foreground voxels during display cropping.
These counts imply a Dice overlap of 0.92443 for this one demonstration case.

## Subsequent four-case comparison

See README-EVALUATION.md. The exact publisher's declared split manifest, model digest and per-sequence fingerprints were independently examined for the four licensed examples, with matching sample bytes and all 16 canonical modality fingerprints and no equal fingerprint in declared train/validation. This verifies published records, not the historical training process. Actual CPU inference completed on all four and yielded mean whole-tumor Dice 0.9215 at the fixed threshold (n=4; curated subset, not external validation). The earlier BRATS_075 prediction bytes reproduced exactly. Model evaluation remains separate from the offline browser.
