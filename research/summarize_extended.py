"""Report the fixed eligible-case evaluation, preserving failures and scope."""
import argparse,json,pathlib,statistics,math
ROOT=pathlib.Path(__file__).resolve().parent
P=json.loads((ROOT/'extended-evaluation-plan.json').read_text())
def report(results,output):
    r=json.loads((results/'extended-evaluation.json').read_text());idx={x['case']:x for x in r['cases']}
    rows=[x for x in idx.values() if x['status']=='complete']
    counts=len(rows)
    lines=['# Section — extended research evaluation','',
        'Whole-tumor segmentation with a pretrained, fixed SegResNet ONNX model. The viewer displays the predictions on the existing four-case gallery. The following cohort is **not** published as a viewer gallery; it enumerates every eligible case after fixed exclusions.','',
        '## Selection and data integrity','',P['selection'],'',
        f"Selected {len(P['selected_cases'])} of {P['eligible_count']} eligible declared test IDs after removing published examples and known duplicate ranges. Acquired exact image and reference members from the official MSD tar using ETag-pinned HTTP Range requests; no whole-archive download. Each image’s four canonical voxel fingerprints must match the publisher’s split records. The evaluated model digest matches its published manifest. The publisher’s architecture comparison used its test set, and exact fingerprints cannot establish patient-level identity across all scans. This is same-dataset research evidence, not pristine external validation.",
        '', 'Data: Medical Segmentation Decathlon Task01 BrainTumour (BraTS 2016/2017), Simpson et al., Antonelli et al.; CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/). Official archive: '+P['official_archive_url']+'. Duplicate caution: '+P['duplicate_source']+'. Model attribution and source: Mohammad Sakib Hossain, pinned release a2759f0, https://huggingface.co/MohammadSakibHossain/brain-tumor-segmentation-mlops/tree/a2759f030872aabc250ec6c6d6c0f7e7f0feee1d.','',
        '## Results','',f'Completed {counts} of {len(P["selected_cases"])} fixed cases. Failed or pending cases are listed explicitly; no replacements or threshold tuning.','',
        '| Case | Reference voxels | Predicted voxels | Missed voxels | Extra voxels | Dice | Status |','|---|---:|---:|---:|---:|---:|---|']
    for c in P['selected_cases']:
        x=idx.get(c)
        if not x or x['status']!='complete':
            lines.append(f'| {c} | — | — | — | — | — | '+('Pending' if x is None else 'Failed: '+x['error'].replace('|','/').replace('\n',' '))+' |')
        else:lines.append(f"| {c} | {x['reference_voxels']:,} | {x['predicted_voxels']:,} | {x['false_negative_voxels']:,} | {x['false_positive_voxels']:,} | {x['dice']:.4f} | Complete |")
    if counts==len(P['selected_cases']):
        mean=statistics.mean(x['dice'] for x in rows);assert math.isclose(mean,r['mean_dice'],abs_tol=1e-12)
        lines.extend(['',f"**Mean Dice: {mean:.4f} across all {counts} additional cases**, median {statistics.median(x['dice'] for x in rows):.4f}, range {min(x['dice'] for x in rows):.4f}–{max(x['dice'] for x in rows):.4f}."])
    else:lines.extend(['','No aggregate Dice is reported because the full predeclared cohort is not complete.'])
    lines.extend(['','Dice measures predicted-vs-reference voxel overlap on known positive glioma scans, not accuracy of detecting tumors across patients. There is no tumor-negative cohort, no clinical deployment, no clinical sensitivity/specificity estimate, and no external-site validation. User-specific data is not collected. The application is a research viewer, not a medical device.','','## Reproduce','','Use the pinned inputs and original release weights, the scripts and official tar index included in this evidence bundle. See EXTENDED-PLAN.md and README-EVALUATION.md; source scans and label bytes remain available from the official release. The raw prediction mask SHA and per-case execution logs are preserved.'])
    output.write_text('\n'.join(lines)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('results',type=pathlib.Path);p.add_argument('report',type=pathlib.Path);a=p.parse_args();report(a.results,a.report)
