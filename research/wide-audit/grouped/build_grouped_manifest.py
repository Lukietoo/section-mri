"""Deterministic source-group reduction for future same-dataset experiments.

No MRI/prediction scores are read. Never use this as proof of patient independence,
or call its test set untouched by previous experiments. Does not change any locked run.
"""
import argparse
import hashlib
import json
from pathlib import Path

FINAL_MAP_SHA = "ad23e4eaacb4b7d3b5557af41d5bbdaf7aa8aadabde90dc114972cbc27719e9f"
SPLIT_SHA = "5e6e8798a31ba50e52b1cb60159eb569db8cb8db0542ec27f59518084c6681b3"
PRIOR_PLAN_SHA = "65449896bbb77a371eb39653c6a27d3efb5dbe571bc190e14a1f35103c98fb32"
PILOT_SHA = "5b491866fc8b7d053e99716ba69f62efe6b2e28e039bc869932a16b46a475ed1"
ORDER = ("test", "val", "train")


def load(path, expected):
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"Unexpected source digest: {path.name}")
    return json.loads(data)


def build(split, components, exposed):
    cases = {c: part for part in ORDER for c in split[part]}
    if len(cases) != sum(len(split[p]) for p in ORDER):
        raise ValueError("Overlapping publisher case IDs")
    seen, rows = set(), []
    retained = {part: [] for part in ORDER}
    for component in sorted(components, key=lambda z: z["component_id"]):
        ids = sorted(component["case_ids"])
        if not ids or len(ids)!=component["size"] or len(set(ids))!=len(ids) or any(i not in cases or i in seen for i in ids):
            raise ValueError("Invalid, duplicate or unknown component IDs")
        parts = {cases[i] for i in ids}
        if parts != set(component["partitions"]):
            raise ValueError("Component partition mismatch")
        seen.update(ids)
        part = next(q for q in ORDER if q in parts)
        keep = min(i for i in ids if cases[i]==part)
        retained[part].append(keep)
        rows.append({"component_id":component["component_id"],"representative":keep,
                     "assigned_partition":part,"all_source_ids":ids,
                     "excluded_redundant_ids":[i for i in ids if i!=keep],
                     "prior_project_exposure_ids":sorted(set(ids)&exposed)})
    if seen != set(cases):
        raise ValueError("Incomplete component coverage")
    return {p:sorted(v) for p,v in retained.items()},rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("research",type=Path);p.add_argument("component_map",type=Path)
    p.add_argument("locked_pilot",type=Path);p.add_argument("output",type=Path)
    a=p.parse_args()
    split=load(a.research/"audit-msd_split.json",SPLIT_SHA)
    source=load(a.component_map,FINAL_MAP_SHA)
    prior=load(a.research/"extended-evaluation-plan.json",PRIOR_PLAN_SHA)
    pilot=load(a.locked_pilot,PILOT_SHA)
    if source["status"]!="complete_image_similarity_component_map" or source["candidate_status_counts"]!={"confirmed":114,"rejected":219}:
        raise ValueError("Only the complete locked source audit is allowed")
    exposed=set(prior["selected_cases"])|set(prior["excluded_demo_cases"])|{i for ids in pilot["partition_ids"].values() for i in ids}
    keep,rows=build(split,source["components"],exposed)
    assert len(rows)==sum(len(v) for v in keep.values())==370 and sum(len(r["excluded_redundant_ids"]) for r in rows)==114
    o={"status":"example_future_source_group_manifest_not_new_test",
       "rule":"One representative per confirmed component; retain the lexicographically first original ID in highest priority partition (test > val > train). No score inputs. Original experiments unchanged.",
       "source_sha256":{"component_map":FINAL_MAP_SHA,"split":SPLIT_SHA,"prior_plan":PRIOR_PLAN_SHA,"locked_pilot":PILOT_SHA},
       "partition_ids":keep,"counts":{k:len(v) for k,v in keep.items()},"retained_groups":len(rows),"excluded_redundant_ids":114,
       "prior_project_exposure_definition":"At least one component ID in known frozen-model evaluation/demo or locked pilot membership. This flag is conservative for these records, not exhaustive historical exposure.",
       "partition_groups_without_recorded_project_exposure":{k:sum(r["assigned_partition"]==k and not r["prior_project_exposure_ids"] for r in rows) for k in ORDER},
       "components":rows,"limitations":"Numerical source-image grouping only. Published partition is not proof of historical training. Do not present as untouched, patient-independent, or external test. Use distinct verified patient/site cohort for confirmatory work."}
    a.output.write_text(json.dumps(o,indent=2)+"\n")
    print(o["counts"],o["partition_groups_without_recorded_project_exposure"])
if __name__=="__main__":main()
