#!/usr/bin/env python3
"""Public-only paired-training provenance check; no raw MRI, weights, inference, or network.

Usage:
  python verify_matched_training_provenance.py primary.zip
  python verify_matched_training_provenance.py final.zip
  python verify_matched_training_provenance.py validation-only.zip --base primary.zip

Checks locked protocol, train-only shuffled case schedule, independently regenerates each
seed's channel mask RNG, patch geometry, both arms' init/schedule SHA references, immutable
275-update completion logs and every evaluation row's recorded weight reference. Actual
weight bytes and original-label overlap are checked by separate private/full verification.
"""
import argparse,collections,hashlib,itertools,json,math,zipfile
import numpy as np
def need(value,reason):
    if not value:raise ValueError(reason)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def verify(path,base=None):
    with zipfile.ZipFile(path) as target:
        fallback=zipfile.ZipFile(base) if base else None
        try:
            def raw(name):return target.read(name) if name in target.namelist() or fallback is None else fallback.read(name)
            def js(name):return json.loads(raw(name))
            lock='evidence/locked-protocol.json';p=js(lock);ph=sha(raw(lock))
            need(p['seeds']==[17,29] and p['steps']==275 and p['patch']==64,'Unexpected locked model schedule')
            audit=js('evidence/data-audit.json');need(sha(raw('evidence/data-audit.json'))==p['audit_sha256'] and audit['partition_ids']==p['partition_ids'] and audit['status']=='pass','Invalid final cohort audit reference')
            train=p['partition_ids']['train'];cases=sum(p['partition_ids'].values(),[]);need(len(train)==43 and len(cases)==len(set(cases))==63,'Wrong/disjoint case cohort')
            shape={r['case']:tuple(max(p['patch'],int(n)) for n in r['crop_shape']) for r in audit['records'] if r['case'] in train}
            need(set(shape)==set(train),'Training case geometry records missing')
            runs={};seed_reports=[]
            for seed in p['seeds']:
                schedule=f'evidence/runs/{seed}-schedule.json';entries=js(schedule);sh=sha(raw(schedule));initial=js(f'evidence/runs/{seed}-initial-state.json')
                need(len(entries)==p['steps'] and [x['step'] for x in entries]==list(range(1,p['steps']+1)),'Schedule updates incomplete')
                # Reproduce independent RNG streams exactly: shuffled epochs before center sampling;
                # modality mask RNG never consumes the patch/center RNG.
                rng=np.random.default_rng(seed);order=[]
                while len(order)<p['steps']:order += list(rng.permutation(train))
                mask_rng=np.random.default_rng(seed+100000)
                for k,x in enumerate(entries):
                    need(x['case']==order[k] and x['case'] in train,'Schedule case order mismatch or held-out case in training')
                    need(x['pool']==('tumor' if k%2==0 else 'brain_non_tumor'),'Patch center-pool schedule mismatch')
                    drop=mask_rng.random()<.5;channel=int(mask_rng.integers(4))
                    need(x['missing_channel']==(channel if drop else None),'Independent modality-drop RNG mismatch')
                    dims=shape[x['case']];center=x['center']
                    need(len(center)==len(dims)==3 and all(type(c)==int and 0<=c<n for c,n in zip(center,dims)),'Patch center outside crop')
                    origin=[max(0,min(c-p['patch']//2,n-p['patch'])) for c,n in zip(center,dims)]
                    need(x['origin']==origin,'Patch origin disagrees with predeclared crop geometry')
                need(initial['seed']==seed and initial['schedule_sha256']==sh and len(initial['initial_state_sha256'])==64,'Initial state/schedule reference mismatch')
                for arm in ('complete','dropout'):
                    path0=f'evidence/runs/{seed}-{arm}';meta=js(path0+'/complete.json');log=js(path0+'/training-log.json')
                    need(meta['seed']==seed and meta['arm']==arm and meta['steps']==len(entries) and meta['protocol_sha256']==ph,'Incorrect completed training arm/protocol')
                    need(meta['initial_state_sha256']==initial['initial_state_sha256'] and meta['schedule_sha256']==sh,'Paired arms do not reference identical initialization and patch schedule')
                    need(len(log)==p['steps'] and [x['step'] for x in log]==list(range(1,p['steps']+1)) and all(math.isfinite(x['loss']) for x in log),'Training loss log has missing/nonfinite steps')
                    times=[x['active_seconds'] for x in log];need(all(math.isfinite(x) and x>0 for x in times) and all(b>a for a,b in zip(times,times[1:])) and abs(times[-1]-meta['active_seconds'])<1e-9,'Training active-time log mismatch')
                    need(len(meta['weights_sha256'])==64 and len(meta['model_state_sha256'])==64,'Invalid final weight/model-state digest reference')
                    runs[seed,arm]=meta
                need(runs[seed,'complete']['weights_sha256']!=runs[seed,'dropout']['weights_sha256'],'Identical final matched-arm weight file references')
                n=collections.Counter(str(x['missing_channel']) for x in entries);seed_reports.append({'seed':seed,'updates_per_arm':p['steps'],'train_cases_used':len(set(x['case'] for x in entries)),'intervention_mask_counts':dict(n),'initial_state_sha256':initial['initial_state_sha256'],'schedule_sha256':sh})
            need(len({r['initial_state_sha256'] for r in seed_reports})==len(p['seeds']),'Distinct seeds unexpectedly reference the same initialization')
            stages=[]
            for stage in ('primary','validation_full'):
                n=f'evidence/eval/{stage}/results.json'
                if n not in target.namelist():continue
                o=js(n);spec=p['evaluation_stages'][stage];ids=p['partition_ids'][spec['partition']];expected=set(itertools.product(ids,spec['seeds'],['complete','dropout'],spec['conditions']))
                need(o['metadata']['protocol_sha256']==ph and o['complete_count']==len(o['rows'])==len(expected),'Incomplete or wrong-protocol evaluation rows')
                actual=set()
                for row in o['rows']:
                    key=(row['case'],row['seed'],row['arm'],row['condition'])
                    need(key in expected and key not in actual,'Unplanned or duplicate evaluation row')
                    need(row['weights_sha256']==runs[row['seed'],row['arm']]['weights_sha256'],'Evaluation weight reference mismatch')
                    actual.add(key)
                need(actual==expected,'Missing locked evaluation rows');stages.append({'stage':stage,'matched_weight_references_verified':len(actual)})
            need(stages,'No complete evaluation stage in target archive')
            return {'status':'paired_training_provenance_verified','scope':'Public metadata and exact independently regenerated RNG schedules; actual weight bytes not bundled/loaded. No results or clinical claims re-evaluated.','protocol_sha256':ph,'total_fixed_training_steps':sum(r['steps'] for r in runs.values()),'seed_reports':seed_reports,'stages':stages}
        finally:
            if fallback:fallback.close()
if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('archive');a.add_argument('--base');args=a.parse_args();print(json.dumps(verify(args.archive,args.base),indent=2))
