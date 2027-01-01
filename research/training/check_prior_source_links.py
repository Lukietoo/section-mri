"""Post-hoc source-only linkage of the locked pilot to previously used case IDs."""
import argparse
import hashlib
import json
from pathlib import Path

PINNED=("ad23e4eaacb4b7d3b5557af41d5bbdaf7aa8aadabde90dc114972cbc27719e9f",
        "65449896bbb77a371eb39653c6a27d3efb5dbe571bc190e14a1f35103c98fb32",
        "5b491866fc8b7d053e99716ba69f62efe6b2e28e039bc869932a16b46a475ed1")


def check(map_path, plan_path, protocol_path):
    data = []
    for path, sha in zip((map_path,plan_path,protocol_path),PINNED):
        raw=path.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=sha:
            raise ValueError(f"Unexpected source: {path.name}")
        data.append(json.loads(raw))
    g,plan,pt=data
    pilot={c:k for k,v in pt["partition_ids"].items() for c in v}
    prior=set(plan["selected_cases"]);nested=set(plan["initial_12_case_ids"]);demo=set(plan["excluded_demo_cases"])
    links=[]
    for component in g["components"]:
        ids=set(component["case_ids"])
        for x in sorted(ids&pilot.keys()):
            for y in sorted(ids&(prior|demo)):
                if x!=y:
                    links.append({"pilot_case":x,"pilot_partition":pilot[x],"prior_case":y,
                                  "prior_role":"frozen_model_evaluation_56" if y in prior else "published_demo_id",
                                  "prior_nested_12":y in nested})
    if len(links)!=4 or sum(x["pilot_partition"]=="test" for x in links)!=2 or any(x["prior_nested_12"] for x in links):
        raise ValueError("Unexpected cross-project linkage")
    return {"scope":"Post-hoc source-only cross-project linkage from complete confirmation graph, not evidence of tuning, shared patient identity, or actual historic training membership. Does not revise locked pilot membership or metrics.",
            "group_map_sha256":PINNED[0],"prior_case_plan_sha256":PINNED[1],"locked_pilot_sha256":PINNED[2],
            "direct_prior_evaluated_or_demo_ids_reused":sorted(set(pilot)&(prior|demo)),"links":links}


if __name__=="__main__":
    a=argparse.ArgumentParser(description=__doc__)
    for name in ("component_map","prior_plan","locked_protocol","out"):a.add_argument(name,type=Path)
    args=a.parse_args()
    args.out.write_text(json.dumps(check(args.component_map,args.prior_plan,args.locked_protocol),indent=2)+"\n")
