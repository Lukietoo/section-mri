# Section

Section is a brain MRI viewer that runs offline in one HTML file. It shows a scan in three linked slices and lets you compare a tumor segmentation model's output with the expert annotation, including exactly where the two disagree.

![Section with the Errors overlay on: green where model and annotation agree, orange where the model missed, blue where it marked extra](media/viewer.png)

[26-second MRI slice walkthrough](media/slice-walkthrough-demo.mp4) · [36-second gallery demo](media/demo.mp4) · [Live model run](media/live-demo.mp4) · [Two-page research brief (PDF)](research/Section-MRI-Research-Brief.pdf)

## Try it

Download [`Section-MRI-Gallery.html`](Section-MRI-Gallery.html) (29 MB) and open it in a recent version of Chrome. Four public, de-identified scans are built in, and nothing is uploaded or fetched.

Click anywhere in a slice and the other two jump to that point. **Errors** colors overlap green, missed tumor orange and extra prediction blue.

The masks in that file were computed ahead of time. To run the model yourself on a CPU (between 26 seconds and 2 minutes per scan so far), follow [live/README.md](live/README.md).

Two more viewers work the same way:

- `Section-MRI-Robustness.html` shows what happens to the mask when one MRI sequence is missing.
- `Section-MRI-Trained-Pilot.html` compares models trained from scratch for this project.

## What we found

Scores are whole-tumor Dice, where 1.0 is a perfect overlap with the annotation.

| Experiment | Result |
|---|---|
| Pretrained SegResNet on 56 test scans | 0.912 mean, with 3 scans below 0.8 |
| Same model with the FLAIR sequence blanked (12 scans) | drops from 0.896 to 0.662 |
| Same model with post-contrast T1 blanked (12 scans) | drops from 0.896 to 0.880 |
| Training from scratch with random sequences blanked, tested on missing sequences (11 scans) | 0.403, worse than 0.457 without it |

We also compared all 484 scans in the dataset with each other and confirmed 114 near-identical pairs. Of those, 48 cross the published train, validation and test split, so some test scans have a near copy in the training or validation set. The 37 test scans with no such copy average 0.901.

The last experiment was meant to make the model cope with missing sequences. It didn't work. The [training report](research/training/Section-MRI-Matched-Training-Final-Report.md) has the details.

## What doesn't work well

- Every scan has a tumor, so this says nothing about whether the model can tell a healthy brain from a sick one.
- All the data comes from one public dataset. Nothing was tested on scans from another hospital.
- The missing sequences are simulated by zeroing a channel, which isn't the same as a scan that never had one.
- The from-scratch models got a small CPU budget (43 training scans, 275 steps each) and are far weaker than the pretrained one.
- The viewers are tested in Chromium on desktop and with an emulated iPhone, not in Safari or on a real phone.

Research and education only. This is not a medical device, so don't use it for diagnosis or on real patient data.

## Check the numbers

```sh
python -m pip install numpy==2.3.5
python research/verify_all.py
```

This rechecks the saved results offline. Rerunning the model is covered in [README-EVALUATION.md](README-EVALUATION.md) (4 scans) and [research/REPRODUCE.md](research/REPRODUCE.md) (56 scans). The browser tests need Playwright: `CHROMIUM=/path/to/chrome node test-input.cjs`.

Everything else is in the [full notes](docs/notes.md).

## Credits

Scans are from the Medical Segmentation Decathlon, Task01 BrainTumour (BraTS 2016 and 2017). The pretrained SegResNet and sample mirror are by Mohammad Sakib Hossain, using Myronenko's 2018 architecture. MRI images and masks here, including the screenshots and videos, are CC BY-SA 4.0. See [DATA-LICENSE.md](DATA-LICENSE.md), [README-SOURCE.md](README-SOURCE.md) and [README-MODEL.md](README-MODEL.md).
