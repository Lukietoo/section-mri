"""Source-rule-only post-hoc descriptive sensitivity check, never a revised primary result.

Exclude from a descriptive summary ONLY the two already identified internal test case IDs
linked by the independently completed source-confirmation graph to prior project source IDs.
Models/weights, recorded predictions and original 11-case primary result are unchanged.
The two training IDs with prior-project links remain in the actual training experiment.
"""
import argparse,json,pathlib,hashlib,statistics
import numpy as np
ROOT=pathlib.Path(__file__).resolve().parent;E=ROOT/'evidence';STAGE=E/'eval'/'primary'
PINNED_LINKS='b167fae1f66d2c8f2ad84dc69e51e30da8879f68eb1bc43b213dd1ea89d1127d'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def run(linkpath):
    assert sha(linkpath)==PINNED_LINKS
    links=json.loads(linkpath.read_text());p=json.loads((E/'locked-protocol.json').read_text())
    assert links['locked_pilot_sha256']==sha(E/'locked-protocol.json') and links['direct_prior_evaluated_or_demo_ids_reused']==[]
    exclude=sorted({x['pilot_case'] for x in links['links'] if x['pilot_partition']=='test'});assert exclude==['BRATS_420','BRATS_466']
    train_links=sorted({x['pilot_case'] for x in links['links'] if x['pilot_partition']=='train'});assert train_links==['BRATS_035','BRATS_387']
    original=p['partition_ids']['test'];ids=[c for c in original if c not in exclude];assert len(original)==11 and len(ids)==9
    r=json.loads((STAGE/'results.json').read_text());v=json.loads((STAGE/'independent-endpoint-verification.json').read_text());assert r['complete_count']==132 and v['status']=='verified_independent_paired_endpoint'
    rows={(a['case'],a['seed'],a['arm'],a['condition']):a['dice'] for a in r['rows']};seeds=p['seeds'];groups={'full':['full'],'flair_zero':['flair_zero'],'t1ce_zero':['t1ce_zero'],'missing_combined':['flair_zero','t1ce_zero']}
    report={}
    for group,conditions in groups.items():
        dd=[];a=[];b=[]
        for case in ids:
            x=statistics.fmean(rows[case,s,'complete',z] for s in seeds for z in conditions);y=statistics.fmean(rows[case,s,'dropout',z] for s in seeds for z in conditions)
            a.append(x);b.append(y);dd.append(y-x)
        diff=np.asarray(dd);rg=np.random.default_rng(20270101);idx=rg.integers(0,len(ids),(10000,len(ids)));ci=np.quantile(diff[idx].mean(axis=1),[.025,.975])
        report[group]={'complete_mean':statistics.fmean(a),'dropout_mean':statistics.fmean(b),'paired_delta_mean':statistics.fmean(dd),'descriptive_unadjusted_case_bootstrap_95':list(map(float,ci)),'positive_cases':sum(x>0 for x in dd),'negative_cases':sum(x<0 for x in dd),'tied_cases':sum(x==0 for x in dd)}
    return {'status':'posthoc_descriptive_prior_link_sensitivity_not_primary','rule':'exclude exactly the two independent source-linked test case IDs from this separate descriptive subset only; no other exclusion or replacement; source rule is not score-based','cross_project_source_links_sha256':PINNED_LINKS,'locked_pilot_sha256':sha(E/'locked-protocol.json'),'source_primary_results_sha256':sha(STAGE/'results.json'),'original_locked_test_count':11,'descriptive_subset_count':9,'excluded_test_ids':exclude,'retained_test_ids':ids,'prior_linked_training_ids_remain_in_actual_training':train_links,'results':report,'limitations':'Not a new independent test, no new inference, not patient-level grouping, source graph links are not proof of shared patients or tuning. Primary 11-case report remains authoritative.'}
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('source_links',type=pathlib.Path);ap.add_argument('out',type=pathlib.Path);a=ap.parse_args();a.out.write_text(json.dumps(run(a.source_links),indent=2)+'\n')
