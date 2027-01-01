# Prior-project source-image linkage, disclosed after the pilot

The final 484-case source audit independently confirmed near-identical registered source image components. The locked pilot itself has 63 distinct case IDs, no confirmed component with multiple retained pilot IDs, and no exact case ID reused from the prior frozen benchmark or its excluded demo IDs. This does not mean independence from previous project source images.

A post-hoc, source-only crosscheck of the final graph against the original 56 case IDs, publisher/demo IDs, and the pilot's locked membership, found exactly four links:

| Retained pilot ID | Pilot partition | Prior counterpart | Prior use |
|---|---|---|---|
| BRATS_035 | Train | BRATS_384 | Frozen-model evaluation (56) |
| BRATS_387 | Train | BRATS_038 | Frozen-model evaluation (56) |
| BRATS_420 | Internal held-out | BRATS_110 | Frozen-model evaluation (56) |
| BRATS_466 | Internal held-out | BRATS_238 | Pretrained demo/gallery |

None links to the motivating fixed 12-case missing-input subset. Numerical source links do not establish the underlying patient's identity, site, or inclusion in historical training. No model, membership, metric or training decision was changed based on these outcomes; all 11 original internal held-out cases remain in the primary report and all 132 predictions remain archived. The two linked training IDs remain in the actual trained models. The full project is not independent of earlier evaluated source images, and the 11-case result should not be interpreted as an untouched patient-disjoint benchmark.

## Optional post-hoc descriptive sensitivity

After observing the original primary result, we computed a separate summary excluding exactly the two confirmed prior-source-linked held-out IDs (420 and 466), without retraining, replacing cases, or selecting on scores. This is a source-rule-only descriptive sensitivity analysis, **not another primary test**.

- Combined missing input: 9 remaining case IDs, mean Dice .47055 complete-trained vs .42235 dropout, paired delta -.04820, descriptive unadjusted case-bootstrap 95% interval [-.09728, -.00530].
- Full input: .63391 versus .48866, paired delta -.14525; all nine worsened.
- Direction agrees with the original 11-case primary results. The original primary remains authoritative; the nine-case subset is not independent validation and no causal leakage claim is made.

The graph-derived link JSON and sensitivity JSON were independently reproduced byte-for-byte using the pinned source component map, original case plan, locked protocol and exact primary results. Use `check_prior_source_links.py` and `posthoc_prior_link_sensitivity.py`; the one-command evidence verifier reproduces both.
