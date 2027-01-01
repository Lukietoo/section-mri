#!/usr/bin/env python3
"""Verify stored post-hoc surface rows and paired summaries without original labels or models.
Usage: python verify_matched_surface_offline.py SURFACE.zip PRIMARY.zip --validation VALIDATION.zip
Or use combined primary/validation final evidence as the second archive. Stdlib only.
Actual physical distances were independently recomputed from original labels in the separate
legacy-method second pass; this verifies published evidence and arithmetic, not distances anew.
"""
import argparse,hashlib,itertools,json,math,statistics,zipfile
def need(ok,msg):
    if not ok:raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def close(a,b):return math.isfinite(a) and math.isfinite(b) and abs(a-b)<=1e-12
def verify(surface,primary,validation=None):
    with zipfile.ZipFile(surface) as z,zipfile.ZipFile(primary) as p:
        q=zipfile.ZipFile(validation) if validation else p
        try:
            def sj(n):return json.loads(z.read(n))
            def pj(n):return json.loads(p.read(n))
            base='evidence/matched_surface/'
            spec=sj('evidence/matched-surface-posthoc-protocol.json');o=sj(base+'results.json');ver=sj(base+'independent-verification.json')
            lock=pj('evidence/locked-protocol.json');locksha=sha(p.read('evidence/locked-protocol.json'))
            need(spec['locked_protocol_sha256']==o['locked_protocol_sha256']==locksha,'Locked protocol mismatch')
            need(sha(z.read('matched_surface_metrics.py'))==spec['analysis_code_sha256'] and sha(z.read('legacy_surface_metrics_reference.py'))==spec['previous_surface_metric_source_sha256'],'Exact surface method/code digest mismatch')
            need(ver['status']=='all168_independent_legacy_surface_metrics_verified' and ver['verified_rows']==168 and ver['analysis_result_sha256']==sha(z.read(base+'results.json')) and ver['posthoc_specification_sha256']==sha(z.read('evidence/matched-surface-posthoc-protocol.json')) and ver['legacy_method_sha256']==spec['previous_surface_metric_source_sha256'] and ver['maximum_absolute_recompute_error_mm']=={'hd95_mm':0.0,'assd_mm':0.0} and ver['independent_numpy_case_macro_summary_verified'],'Actual legacy recomputation verification mismatch')
            need(o['status']=='all168_source_overlap_verified_boundary_metrics_complete' and len(o['rows'])==168,'Surface grid incomplete')
            audit=pj('evidence/data-audit.json');need(sha(p.read('evidence/data-audit.json'))==lock['audit_sha256'],'Source audit digest mismatch')
            refs={r['case']:r['label_sha256'] for r in audit['records']}
            rows={}
            for r in o['rows']:
                k=(r['stage'],r['case'],r['seed'],r['arm'],r['condition']);need(k not in rows,'Duplicate boundary row');rows[k]=r
            matched=set();stage_results=[]
            for stage,arc in [('primary',p),('validation_full',q)]:
                src=f'evidence/eval/{stage}/results.json';source_bytes=arc.read(src);digest=sha(source_bytes)
                need(digest==spec['source_result_sha256'][stage]==o['source_result_sha256'][stage],'Exact source prediction result digest mismatch')
                orig=json.loads(source_bytes);setting=lock['evaluation_stages'][stage];ids=lock['partition_ids'][setting['partition']];seeds=setting['seeds'];arms=['complete','dropout'];conds=setting['conditions']
                expected=set(itertools.product(ids,seeds,arms,conds))
                need(orig['complete_count']==len(orig['rows'])==len(expected) and {(r['case'],r['seed'],r['arm'],r['condition']) for r in orig['rows']}==expected,'Locked stage grid incomplete')
                for a in orig['rows']:
                    key=(stage,a['case'],a['seed'],a['arm'],a['condition']);need(key in rows and key not in matched,'Missing/duplicate paired surface row');b=rows[key];matched.add(key)
                    m=f'evidence/eval/{stage}/'+a['mask_file'];need(sha(arc.read(m))==a['mask_sha256']==b['prediction_sha256'] and refs[a['case']]==b['reference_sha256'],'Exact prediction/reference provenance mismatch')
                    need(all(a[n]==b[n] for n in ('reference_voxels','prediction_voxels','overlap_voxels')) and close(a['dice'],b['dice']),'Original exact count/Dice mismatch')
                    rc,pc,ic=(b[n] for n in ('reference_voxels','prediction_voxels','overlap_voxels'));need(rc>0 and 0<=ic<=min(rc,pc) and close(2*ic/(rc+pc),b['dice']),'Invalid Dice integer-count check')
                    if pc>0:need(b['status']=='complete' and all(x is not None and math.isfinite(x) and x>=0 for x in (b['hd95_mm'],b['assd_mm'])),'Missing/invalid nonempty boundary distance')
                    else:need(b['status']=='undefined_empty_mask' and b['hd95_mm'] is None and b['assd_mm'] is None,'Empty mask silently assigned distance')
                groups={c:[c] for c in conds}
                if stage=='primary':groups['missing_combined']=['flair_zero','t1ce_zero']
                summary=o['summaries'][stage];need(summary['cases']==len(ids) and summary['seeds']==seeds and set(summary['condition_pairs'])==set(groups),'Boundary summary scope mismatch')
                deltas={}
                for g,cs in groups.items():
                    deltas[g]={}
                    for metric in ['hd95_mm','assd_mm']:
                        r=summary['condition_pairs'][g][metric];raw=[rows[stage,c,s,a,z0][metric] for c in ids for s in seeds for a in arms for z0 in cs]
                        if any(x is None for x in raw):
                            need(r['status']=='undefined_empty_present' and r['defined_rows']==sum(x is not None for x in raw),'Undefined group not reported');continue
                        a=[statistics.fmean(rows[stage,c,s,'complete',z0][metric] for s in seeds for z0 in cs) for c in ids]
                        b=[statistics.fmean(rows[stage,c,s,'dropout',z0][metric] for s in seeds for z0 in cs) for c in ids];dd=[y-x for x,y in zip(a,b)]
                        need(r['status']=='all_defined' and all(close(x,r[k]) for k,x in [('complete_mean_mm',statistics.fmean(a)),('dropout_mean_mm',statistics.fmean(b)),('paired_delta_mm',statistics.fmean(dd)),('paired_delta_median_mm',statistics.median(dd))]),'Stored paired boundary arithmetic mismatch')
                        need((r['dropout_worse_cases'],r['dropout_better_cases'],r['ties'])==(sum(x>0 for x in dd),sum(x<0 for x in dd),sum(x==0 for x in dd)),'Stored boundary direction counts mismatch')
                        need(len(r['per_case'])==len(ids) and all(z['case']==c and close(z['complete_mm'],x) and close(z['dropout_mm'],y) and close(z['delta_mm'],d) for z,c,x,y,d in zip(r['per_case'],ids,a,b,dd)),'Stored paired per-case boundary rows mismatch')
                        deltas[g][metric]=r['paired_delta_mm']
                stage_results.append({'stage':stage,'rows':len(expected),'paired_dropout_minus_complete_mm':deltas})
            need(matched==set(rows) and len(matched)==168,'Extra or omitted boundary rows')
            need(z.read('evidence/posthoc-interpretation.json')==z.read('evidence/posthoc-interpretation-reproduced.json'),'Relative-gap note reproduction bytes differ')
            return {'status':'public_surface_evidence_consistency_verified','scope':'Stored boundary rows and exact source masks/digests + paired arithmetic verified; no original labels/model weights loaded and no distances newly computed. Actual distances independently recomputed in separate full legacy pass.','rows':168,'stages':stage_results}
        finally:
            if q is not p:q.close()
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('surface');a.add_argument('primary');a.add_argument('--validation');p=a.parse_args();print(json.dumps(verify(p.surface,p.primary,p.validation),indent=2))
