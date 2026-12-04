"""Registered descriptive metrics; paired outcomes, not motives or policy adoption."""
import argparse
import collections
import gzip
import json
from pathlib import Path

from support import ROOT, canonical, sha, write_new


def summarize(folder):
    receipt=json.loads((folder/"receipt.json").read_bytes())
    rows=[]
    for world in receipt["worlds"]:
        cid=world["config"]["id"]
        raw=gzip.decompress((folder/(cid+"-analysis.json.gz")).read_bytes())
        assert sha(raw)==world["analysis_raw_sha256"]
        a=json.loads(raw);events=a["ecology"]["events"]
        total=collections.Counter();late=collections.Counter()
        for window in a["windows"]:
            total.update(window["counts"])
            if window["start"]>=1536:late.update(window["counts"])
        material={};exhaustion={}
        mode=world["config"]["environment"];n=world["config"]["population"]
        from reader import initial_environment
        initial=initial_environment(mode,n)
        for key,site in a["ecology"]["environment"]["sites"].items():
            starts=[e for e in events if str(e["place"])==key and e["phase"]=="Started"]
            first_missing=0 if any(initial["sites"][key][k]==0 for k in ["biomass","water","energy"]) else None
            limit=min(initial["sites"][key][k] for k in ["biomass","water","energy"])
            exhausted=starts[limit-1]["tick"] if limit>0 and len(starts)>=limit else None
            exhaustion[key]={"missing_prerequisite_at_init":first_missing is not None,"first_input_exhaustion":exhausted}
            material[key]=site
        bodies=json.loads(gzip.decompress((folder/(cid+"-final.json.gz")).read_bytes()))["payload"]["state"]["history"]
        boundary={b["tick"]:b for b in a["ecology"]["boundaries"]}
        discrepancies=[];known_loses=[]
        for r in bodies:
            if "Decision" not in r["kind"]:continue
            d=r["kind"]["Decision"];view=d["view"];own=view["own"]
            actual=boundary[r["tick"]]["source_food_by_place"][str(own["place"])]
            belief=next((b for b in own["beliefs"] if b["place"]==own["place"]),None)
            if actual>0 and (belief is None or belief["stock"]==0):
                discrepancies.append({"record":r["id"],"tick":r["tick"],"actor":r["actor"],"scope":"local","place":own["place"],"actual_stock":actual,"belief":belief,"selected":d["choice"]["selected"]})
            for place in view["neighbors"]:
                remote=boundary[r["tick"]]["source_food_by_place"][str(place)]
                known=next((b for b in own["beliefs"] if b["place"]==place),None)
                if remote>0 and (known is None or known["stock"]==0):
                    discrepancies.append({"record":r["id"],"tick":r["tick"],"actor":r["actor"],"scope":"adjacent","place":place,"actual_stock":remote,"belief":known,"selected":d["choice"]["selected"]})
            if any(c["action"]=="Gather" for c in d["choice"]["candidates"]) and d["choice"]["selected"]!="Gather":
                known_loses.append({"record":r["id"],"tick":r["tick"],"actor":r["actor"],"selected":d["choice"]["selected"]})
        hunger={i:p["hunger_area"] for i,p in a["individuals"].items()}
        stocks=a["ecology"]["boundaries"]
        rows.append({"id":cid,"config":world["config"],"runtime":world["runtime"],"records":a["records"],
                     "food_balance":a["food_balance"],"production":a["ecology"]["produced"],"late_production":sum(e["phase"]=="Produced" and e["tick"]>=1536 for e in events),
                     "inputs":material,"input_exhaustion":exhaustion,"unused_new_food_bounds":a["ecology"]["unused_produced_bounds"],
                     "counts":dict(sorted(total.items())),"late_counts":dict(sorted(late.items())),
                     "positive_source_boundary_samples":sum(b["source_food"]>0 for b in stocks),"late_positive_source_boundary_samples":sum(b["source_food"]>0 and b["tick"]>=1536 for b in stocks),
                     "positive_source_free_gatherer_boundary_samples":sum(bool(b["free_actors_at_positive_gather_site"]) for b in stocks),
                     "hunger_sums":hunger,"total_hunger_sum":sum(hunger.values()),"terminal_hunger":{i:p["terminal"]["hunger"] for i,p in a["individuals"].items()},
                     "terminal_owned_food":{i:p["terminal"]["food"] for i,p in a["individuals"].items()},
                     "nonzero_trust_candidate_terms":a["score_links"],"memory_evictions":a["memory_evictions"],
                     "directed_numerical_trust_updates":sum(len(p["updates"]) for p in a["directed_relationships"]),
                     "information_discrepancy_count":len(discrepancies),"late_information_discrepancy_count":sum(d["tick"]>=1536 for d in discrepancies),"information_discrepancy_witnesses":discrepancies[:12],"late_information_discrepancy_witnesses":[d for d in discrepancies if d["tick"]>=1536][:12],
                     "known_gather_loses_count":len(known_loses),"known_gather_loses_witnesses":known_loses[:12]})
        del a,bodies,raw
    for row in rows:
        baseline=next(r for r in rows if r["config"]["population"]==row["config"]["population"] and r["config"]["seed"]==row["config"]["seed"] and r["config"]["environment"]=="Finite")
        deltas={i:value-baseline["hunger_sums"][i] for i,value in row["hunger_sums"].items()}
        row["paired_finite"]={"baseline":baseline["id"],"consumed_delta":row["food_balance"]["consumed"]-baseline["food_balance"]["consumed"],"hunger_sum_delta":row["total_hunger_sum"]-baseline["total_hunger_sum"],"actor_hunger_sum_deltas":deltas,"actors_lower_hunger":sum(d<0 for d in deltas.values()),"actors_higher_hunger":sum(d>0 for d in deltas.values()),"actors_equal_hunger":sum(d==0 for d in deltas.values()),"joint_completion_delta":row["counts"].get("gathered_together",0)-baseline["counts"].get("gathered_together",0),"transfer_delta":row["counts"].get("shared_food",0)-baseline["counts"].get("shared_food",0)}
    return {"schema":"settlement-v3-findings/v1","rows":rows,"definitions":"All comparisons matched population/seed/horizon; hunger sums over boundaries0..H. Late means tick1536 through2048 inclusive. Positive end-boundary stock can miss food immediately harvested at production: also report produced/harvested events. Information discrepancies and losing known Gather candidates are observations, not proof of preventable harms. Food is fungible; unused production bounds are not exact unit attribution. No infinite ecological/social sustainability inference."}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("campaign",type=Path);p.add_argument("--output",type=Path,required=True)
    args=p.parse_args();write_new(args.output,summarize(args.campaign))
