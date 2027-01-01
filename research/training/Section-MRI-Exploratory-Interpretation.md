# Exploratory interpretation of the completed matched pilot

This note is a **post-hoc descriptive analysis of the already frozen and independently verified 132 primary results**, not a new predeclared success criterion. It does not change the negative primary conclusion and was not used to alter models, training, cases or thresholds.

An instructive distinction: a model can show a smaller decline from its own complete-input baseline while having worse absolute missing-input accuracy. That is why the prespecified primary endpoint used absolute Dice under missing sequences plus a separate full-input nondegradation check.

| Input removed | Complete-trained gap vs its full input | Dropout-trained gap vs its full input | Relative gap contrast (B−A) | Descriptive case bootstrap 95% |
|---|---:|---:|---:|---:|
| flair_zero | -0.293 | -0.087 | +0.206 | [+0.135, +0.286] |
| t1ce_zero | -0.002 | -0.027 | -0.025 | [-0.040, -0.009] |
| missing_combined | -0.148 | -0.057 | +0.091 | [+0.056, +0.127] |

For the combined missing condition, dropout reduced the *relative degradation gap* but lowered the absolute missing-input Dice by .054 and complete-input Dice by .145. FLAIR removal was the one condition where absolute Dice improved (+.061), with a descriptive interval crossing zero; T1ce-removed and full inputs worsened. The relative gap alone would therefore make the intervention appear more robust even while its primary absolute performance deteriorated. These are descriptive case-level observations under two seeds and a limited 275-update budget; not evidence of general benefit or harm.

## Segmentation volume diagnostic
Relative signed volume error = (predicted voxels − reference voxels)/reference voxels; positive values indicate larger predicted volumes. These errors are not diagnostic sensitivity and can be inflated by small reference tumors.

| Arm | Condition | Mean signed relative error | Mean absolute relative error |
|---|---|---:|---:|
| complete | full | +1.627 | 1.646 |
| complete | flair_zero | -0.282 | 0.657 |
| complete | t1ce_zero | +1.555 | 1.568 |
| dropout | full | +4.085 | 4.085 |
| dropout | flair_zero | +2.812 | 2.826 |
| dropout | t1ce_zero | +4.343 | 4.343 |

These volume summaries suggest substantial oversegmentation in the short-budget pilot for some cases; they do not establish a cause. A larger, properly locked patient-disjoint follow-up should predeclare adequate training budget and evaluate calibration/volume error and absolute missing-input Dice together. No threshold or dropout probability was changed using these results.
