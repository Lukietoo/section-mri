# Source-group-aware manifest for future training

A deterministic **example for a future same-dataset experiment**, generated from the complete 484-image numerical source audit. This does not revise the original frozen-model benchmark or locked 63-case pilot, and no model was trained or evaluated using this example manifest.

## Rule

One representative per confirmed source-image component. If a component spans published partitions, retain the lexicographically smallest existing identifier in the highest-priority partition: test > validation > train. This avoids moving a published test ID into the proposed training/validation set and leaves exactly one source representative per confirmed component. Annotations and model scores are not used in the selection. The confirmed components are source-image groups, not authoritative subject groups.

| Original published partition | Original IDs | Proposed representatives |
|---|---:|---:|
| Train | 340 | 235 |
| Validation | 72 | 66 |
| Test | 72 | 69 |
| Total | 484 | 370 |

All 114 duplicate-group redundant IDs are excluded once; none of the 370 source components spans the new partitions. 64 of 69 proposed test components contain at least one recorded prior frozen-model evaluation/demo or pilot ID; only five have no recorded project exposure under this limited record set. **Do not call this an untouched test set**, even for the five. A genuinely confirmatory next study requires an independent cohort with verified patient/study grouping, explicit exclusion from training/tuning, and a frozen evaluation plan. The original frozen model's historical training membership is unknown; no patient/site independence claim.

## Reproduction

Unzip the committed full source-audit and matched-training primary evidence archives in separate temporary folders. Use the exact original baseline research directory, the full source audit's component map, and the matched training's locked protocol:

```sh
python build_grouped_manifest.py ../ /tmp/audit/evidence/component-map.json /tmp/primary/evidence/locked-protocol.json grouped-manifest.json
python -m unittest discover -s . -p test_grouped_manifest.py -v
```

All source digests are pinned; incomplete, overlapping, missing and misclassified component records fail closed. The actual 484-ID run produced SHA-256 `687f7045755b04544943564c0a24ecac8348fa2ad5d64f955a09b42a5e54cf52`. Four negative/positive unit tests passed. The manifest includes retained IDs, all component membership, excluded redundant IDs, and recorded prior-project exposure flags. No original MRI data, labels, weights or scores are included. Dataset: MSD Task01 BrainTumour/BraTS, CC BY-SA 4.0.
