#!/usr/bin/env python3
"""Generate descriptive paired research results, including incomplete/failed jobs."""
import argparse,csv,hashlib,json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parent
PROTOCOL=ROOT/"protocol.json"
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def paired_summary(rows, expected):
    if len(rows)!=expected or not all(r["status"]=="complete" for r in rows):return None
    x=np.asarray([r["dice"] for r in rows],dtype=np.float64)
    base=np.asarray([r["baseline_dice"] for r in rows],dtype=np.float64)
    d=x-base
    rng=np.random.default_rng(1729)
    draws=d[rng.integers(0,expected,size=(10_000,expected))].mean(axis=1)
    return {"n":expected,"mean_dice":float(x.mean()),"median_dice":float(np.median(x)),
            "min_dice":float(x.min()),"max_dice":float(x.max()),"same_cohort_baseline_mean":float(base.mean()),
            "mean_delta":float(d.mean()),"median_delta":float(np.median(d)),
            "min_delta":float(d.min()),"max_delta":float(d.max()),
            "paired_bootstrap_95pct":[float(i) for i in np.quantile(draws,[.025,.975])],
            "cases_lower":int((d<0).sum()),"cases_equal":int((d==0).sum()),"cases_higher":int((d>0).sum()),
            "empty_predictions":sum(r["predicted_voxels"]==0 for r in rows),
            "mean_inference_seconds":float(np.mean([r["inference_seconds"] for r in rows]))}
def format_num(x):return "—" if x is None else f"{x:.4f}"
def generate(out,dest):
    protocol=json.loads(PROTOCOL.read_text());results=json.loads((out/"results.json").read_text())
    if sha(PROTOCOL)!=results["protocol_sha256"]: raise ValueError("Protocol/results identity mismatch")
    jobs={}
    for r in results["jobs"]:
        key=(r["case"],r["condition"])
        if key in jobs:raise ValueError("Repeated job")
        jobs[key]=r
        if r["status"]=="complete" and sha(out/r["file"])!=r["prediction_sha256"]:raise ValueError(f"Saved prediction digest mismatch: {key}")
    cohort=protocol["cohort"];conditions=protocol["primary_conditions"];optional=protocol["exploratory_condition"]
    control=jobs.get((cohort[0],"complete_control"))
    control_ok=bool(control and control["status"]=="complete" and control["exact_baseline_voxel_match"])
    if jobs and not control_ok and any(c!="complete_control" for _,c in jobs):raise ValueError("Primary experiment lacks verified control")
    summary={}
    for c in conditions:summary[c]=paired_summary([jobs[(i,c)] for i in cohort if (i,c) in jobs],len(cohort))
    summary[optional]=paired_summary([jobs[(i,optional)] for i in protocol["exploratory_cases"] if (i,optional) in jobs], len(protocol["exploratory_cases"]))
    both=all(summary[c] is not None for c in conditions)
    optional_pair=None
    if summary[optional] is not None and all((i,conditions[0]) in jobs and jobs[(i,conditions[0])]["status"]=="complete" for i in protocol["exploratory_cases"]):
        paired_cases=protocol["exploratory_cases"];copy=[jobs[(i,optional)]["dice"] for i in paired_cases];zeros=[jobs[(i,conditions[0])]["dice"] for i in paired_cases]
        optional_pair={"n":len(copy),"mean_zero":float(np.mean(zeros)),"mean_copy":float(np.mean(copy)),
                       "mean_copy_minus_zero":float(np.mean(np.asarray(copy)-np.asarray(zeros))),
                       "copy_higher_count":sum(c>z for c,z in zip(copy,zeros))}
    summary["copy_vs_zero_exploratory"]=optional_pair
    summary["primary_complete_control"]=control_ok
    summary["primary_completion"]={c:sum((i,c) in jobs and jobs[(i,c)]["status"]=="complete" for i in cohort) for c in conditions}
    if both:
        x=np.asarray([jobs[(i,conditions[0])]["dice"] for i in cohort]);y=np.asarray([jobs[(i,conditions[1])]["dice"] for i in cohort])
        summary["channel_contrast_flair_minus_t1ce"]=float((x-y).mean())
    summary["failures"]=[r for r in jobs.values() if r["status"]=="failed"]
    dest.mkdir(parents=True,exist_ok=True);(dest/"summary.json").write_text(json.dumps(summary,indent=2,allow_nan=False)+"\n")
    fields=["case","condition","status","baseline_dice","dice","dice_delta","precision","voxel_recall","predicted_voxels","reference_voxels","false_positive_voxels","false_negative_voxels","prediction_reference_volume_ratio","agreement_dice_with_baseline","windows","inference_seconds","prediction_sha256","file","error"]
    with (dest/"per_case.csv").open("w",newline="") as handle:
        writer=csv.DictWriter(handle,fieldnames=fields,extrasaction="ignore");writer.writeheader()
        for case in cohort:
            for condition in conditions+([optional] if case in protocol["exploratory_cases"] else []):
                writer.writerow(jobs.get((case,condition),{"case":case,"condition":condition,"status":"not_run"}))
    report=["# Section MRI — frozen-model missing-sequence robustness pilot","",
            "**Research only. Not a diagnostic or screening tool. No new model was trained.**","",
            "## Question and locked method","",protocol["research_question"],"",
            f"Protocol SHA-256: {results['protocol_sha256']}. Same previously fixed 12 non-demo MSD test-manifest IDs; no score-based selection. Existing baseline was known before this pilot. The 56-case parent evaluation is not the denominator of this ablation.","",
            "The frozen four-channel SegResNet ONNX model received complete-input per-sequence z-normalization, the same complete-input crop and the same 160³ sliding windows, then either normalized FLAIR or T1ce was set to zero. Only the selected input channel changed, and the full-image reference labels were used only after prediction. No weights or thresholds changed. Whole-tumor Dice is 2×intersection/(predicted+reference foreground), with each case equally weighted. The full-volume reference is positive for every case; an empty predicted mask receives zero Dice.","",
            "The original complete-input crop uses all four sequences; this isolates model input dependency and is not proof of handling prospectively missing acquisitions. T2 copy into FLAIR, if run, is a synthetic tensor substitution—not an actual FLAIR image or medical recommendation.","",
            "## Verification and results","",
            f"Complete-input control on {cohort[0]}: **{'exact voxel match to saved parent mask' if control_ok else 'not yet verified'}**. Primary conditions: {summary['primary_completion'][conditions[0]]}/12 FLAIR-zero; {summary['primary_completion'][conditions[1]]}/12 T1ce-zero. No pooled mean is calculated for an incomplete condition.","",
            "| Condition | n | Mean Dice | Same-case full input | Mean paired Δ | 95% paired bootstrap interval of Δ | Lower / same / higher |",
            "|---|---:|---:|---:|---:|---:|---:|"]
    for c,label,n in [(conditions[0],"FLAIR zero",12),(conditions[1],"T1ce zero",12),(optional,"FLAIR slot ← T2 (exploratory)",4)]:
        s=summary[c];complete=sum(r["condition"]==c and r["status"]=="complete" for r in jobs.values())
        if s is None:report.append(f"| {label} | {complete}/{n} | — | — | — | — | — |")
        else:report.append(f"| {label} | {s['n']} | {s['mean_dice']:.4f} | {s['same_cohort_baseline_mean']:.4f} | {s['mean_delta']:+.4f} | [{s['paired_bootstrap_95pct'][0]:+.4f}, {s['paired_bootstrap_95pct'][1]:+.4f}] | {s['cases_lower']} / {s['cases_equal']} / {s['cases_higher']} |")
    report += ["","Intervals are deterministic percentile bootstrap summaries of paired differences (10,000 resamples, seed 1729) rather than confirmatory inference or external clinical estimates. Small known same-dataset cohort, no multiplicity-adjusted claims.",""]
    if both:
        primary=[summary[c]["mean_delta"] for c in conditions]
        report += [f"Primary directional hypothesis (both removals reduce mean paired WT Dice): **{'observed in this pilot' if all(d<0 for d in primary) else 'not fully supported by this pilot'}**. The descriptive FLAIR-zero minus T1ce-zero mean difference is {summary['channel_contrast_flair_minus_t1ce']:+.4f}. Causality beyond this controlled model input intervention is not claimed.",""]
    if optional_pair:
        report += [f"Exploratory fixed four-case comparison: zeroed FLAIR mean {optional_pair['mean_zero']:.4f}, T2 copy mean {optional_pair['mean_copy']:.4f}; copy-minus-zero Δ {optional_pair['mean_copy_minus_zero']:+.4f}, improved in {optional_pair['copy_higher_count']}/4. This fixed pilot cannot establish whether copy substitution generalizes; we did not tune or choose a final imputation rule.",""]
    report += ["### Individual cases (all fixed IDs)","","| Case | Full-input Dice | FLAIR zero | T1ce zero | Copy T2 (first four) |","|---|---:|---:|---:|---:|"]
    for i in cohort:
        rs=[jobs.get((i,c)) for c in conditions+[optional]];base=next((r["baseline_dice"] for r in rs if r is not None),None)
        def display(r):
            if r is None:return "—"
            return format_num(r.get("dice")) if r["status"]=="complete" else "FAILED"
        report.append("| "+" | ".join([i,format_num(base)]+[display(r) for r in rs])+" |")
    report+=["","All case-level Dice, false-positive/false-negative voxel counts, recall, precision, volumes, same-model mask agreement, inference time and prediction hashes are captured in per_case.csv and results.json. Any failed jobs are retained; no dropped or substituted cases.",""]
    if summary["failures"]:report+=["### Failed jobs",""]+[f"- {r['case']} / {r['condition']}: {r['error']}" for r in summary["failures"]]+[""]
    report+=["## Interpretation and next research experiment","",
             "This is a reproducible baseline for an existing research problem, not a novel missing-modality model. It measures sensitivity of one frozen pretrained architecture on controlled perturbations. Real missing acquisitions, diagnostic cohorts, different scanner sites, tumor-negative data, and clinical endpoints remain untested. Exact known duplicate exclusions and publisher split fingerprints do not prove absence of all patient/site overlap. No medical decisions should be based on this viewer or these masks.","",
             "A subsequent controlled study should compare the same architecture and training budget with/without training-time modality dropout, identical preprocessing/loss and several predeclared training seeds. Group repeat visits/duplicates at patient level; train and tune only on disjoint training/validation groups, freezing all choices before untouched external testing. Use sequence dropout on normalized inputs during training, choose drop probabilities on validation only, and report paired whole-tumor, tumor-core and enhancing-tumor metrics only after verifying label definitions and output semantics. Compare full-input accuracy alongside predeclared missing-sequence conditions, case-level failure rates and runtime. Reserve a genuinely untouched study set; the current 12 have been inspected and the 56 complete-input scores are already known. No new training was executed in this pilot.","",
             "## Primary literature",""]
    for source in protocol["primary_sources"]:report.append(f"- [{source['citation']}]({source['url']}) — {source['relevance']}")
    report+=["- [Havaei et al., HeMIS: Hetero-Modal Image Segmentation (MICCAI 2016)](https://arxiv.org/abs/1607.05194) — prior work learns shared modality embeddings rather than requiring explicit image imputation; another comparator for a later research study.","",
             "## Data and model provenance","",
             "Images and annotations: [Medical Segmentation Decathlon Task01 BrainTumour](http://medicaldecathlon.com/), BraTS public 2016/2017 data, CC BY-SA 4.0. The parent evaluation evidence documents source archive ETag, tar member ranges and byte hashes, publisher-declared test split, per-sequence canonical fingerprints, exclusions of known repeated scans, and all 56 baseline masks. Each of the 12 original images, reference masks and saved parent predictions has been checked against its parent hash. Model: pretrained SegResNet weights by Mohammad Sakib Hossain (architecture Myronenko), [pinned model card](https://huggingface.co/MohammadSakibHossain/brain-tumor-segmentation-mlops/blob/a2759f030872aabc250ec6c6d6c0f7e7f0feee1d/README.md), CC BY-SA 4.0; weights and original images not bundled. Derived predictions are marked as research masks and licensed under CC BY-SA 4.0.","",
             f"Runtime: Python {results['python']}, NumPy {results['numpy']}, nibabel {results['nibabel']}, ONNX Runtime {results['onnxruntime']}, single CPU inference thread. Model SHA-256: {results['model_sha256']}.","","See README.md for commands and exact source/evidence requirements."]
    (dest/"Section-MRI-Robustness-Report.md").write_text("\n".join(report)+"\n");print(json.dumps(summary,indent=2))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("out",type=Path);p.add_argument("report_destination",type=Path)
    a=p.parse_args(); generate(a.out,a.report_destination)
