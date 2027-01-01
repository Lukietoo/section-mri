"""Reproduce exploratory relative-drop and volume-error interpretation from locked primary rows.
This is post-hoc, not a revised primary endpoint and not an inference/training/tuning job.
"""
import argparse,json,pathlib,statistics,numpy as np
ROOT=pathlib.Path(__file__).resolve().parent;E=ROOT/'evidence';STAGE=E/'eval'/'primary'
def derive():
    p=json.loads((E/'locked-protocol.json').read_text());d=json.loads((STAGE/'results.json').read_text());v=json.loads((STAGE/'independent-endpoint-verification.json').read_text())
    assert v['status']=='verified_independent_paired_endpoint' and d['complete_count']==132
    rows={(a['case'],a['seed'],a['arm'],a['condition']):a for a in d['rows']};ids=p['partition_ids']['test'];seeds=p['seeds'];rngseed=20270101
    out={}
    for name,conds in [('flair_zero',['flair_zero']),('t1ce_zero',['t1ce_zero']),('missing_combined',['flair_zero','t1ce_zero'])]:
        vals=[]
        for c in ids:
            def mean(arm,cs):return statistics.fmean(rows[c,s,arm,z]['dice'] for s in seeds for z in cs)
            af=mean('complete',['full']);bf=mean('dropout',['full']);am=mean('complete',conds);bm=mean('dropout',conds)
            ga=am-af;gb=bm-bf;vals.append((c,af,bf,am,bm,ga,gb,gb-ga))
        dif=np.array([x[7] for x in vals]);idx=np.random.default_rng(rngseed).integers(0,len(dif),(10000,len(dif)));ci=np.quantile(dif[idx].mean(1),[.025,.975])
        out[name]={'complete_full_mean':statistics.fmean(x[1] for x in vals),'dropout_full_mean':statistics.fmean(x[2] for x in vals),'complete_missing_mean':statistics.fmean(x[3] for x in vals),'dropout_missing_mean':statistics.fmean(x[4] for x in vals),'complete_gap':statistics.fmean(x[5] for x in vals),'dropout_gap':statistics.fmean(x[6] for x in vals),'relative_gap_contrast':statistics.fmean(x[7] for x in vals),'descriptive_unadjusted_case_bootstrap_95':list(map(float,ci))}
    vol={}
    for arm in ['complete','dropout']:
        vol[arm]={}
        for z in ['full','flair_zero','t1ce_zero']:
            vol[arm][z]={'mean_signed_relative_volume_error':statistics.fmean(rows[c,s,arm,z]['signed_volume_error_fraction'] for c in ids for s in seeds),'mean_absolute_relative_volume_error':statistics.fmean(rows[c,s,arm,z]['absolute_volume_error_fraction'] for c in ids for s in seeds)}
    return {'status':'posthoc_exploratory_interpretation_only','scope':'Derived from fully verified primary test rows, after locked study. Not a predeclared endpoint, no model selection/tuning or additional inference. Descriptive unadjusted case bootstrap intervals. Case-level not patient-independent.','relative_missing_gap':out,'volume_error':vol}
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--output',type=pathlib.Path,default=E/'posthoc-interpretation-reproduced.json');args=ap.parse_args();args.output.write_text(json.dumps(derive(),indent=2)+'\n')
