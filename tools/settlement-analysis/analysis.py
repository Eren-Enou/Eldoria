"""Independent read-only settlement ledger and local-policy reconstruction.

This is a verifier/projection of recorded execution, not a simulation driver.
It never invents actions, advances a world or feeds archives into cognition.
"""
import collections
import copy
import gzip
import json
from pathlib import Path

from campaign import canonical, sha, source


def variant(value):
    return (value, {}) if isinstance(value, str) else next(iter(value.items()))


def action_key(a):
    k, v = variant(a)
    rank = ["Wait", "Eat", "Gather", "Travel", "Invite", "Accept", "Decline"].index(k)
    if k == "Travel":
        return rank, v["to"]
    if k == "Invite":
        return rank, v["to"], ["RequestFood", "OfferFood", "GatherTogether"].index(v["kind"])
    if k in ("Accept", "Decline"):
        return rank, v["invitation"]
    return (rank,)


def choices(view):
    own, remaining = view["own"], view["remaining"]
    deficit = max(0, own["reserve_goal"] - own["food"])
    stocks = {b["place"]: b["stock"] for b in own["beliefs"]}
    stock = stocks.get(own["place"], 0)
    trust = {r["other"]: r["trust"] for r in own["relationships"]}
    cooling = {m["other"] for m in own["memories"] if m["other"] is not None and view["tick"] - m["tick"] < 12}
    result = []
    def add(action, **terms):
        result.append({"action": action, "score": sum(terms.values()), "terms": dict(sorted(terms.items()))})
    def invite(to, kind, **terms):
        add({"Invite": {"to": to, "kind": kind}}, **terms)
    add("Wait", rest=0)
    if own["food"] > 0 and own["hunger"] >= 30 and remaining >= 1:
        add("Eat", hunger=own["hunger"], relief=15)
    if stock > 0 and deficit > 0 and remaining >= 3:
        add("Gather", need=own["hunger"] // 2, reserve=deficit * 12, work=16, self_reliance=own["caution"] // 4)
    if deficit > 0 and remaining >= 2:
        for to in view["neighbors"]:
            opportunity = 18 if to not in stocks else 32 if stocks[to] > 0 else -100
            add({"Travel": {"to": to}}, reserve=deficit * 8, opportunity=opportunity,
                local_work=-30 if stock > 0 else 0, hunger=own["hunger"] // 5)
    if remaining >= 3:
        for p in view["people"]:
            if not p["available"] or p["id"] == own["id"] or p["id"] in cooling:
                continue
            t = int(trust.get(p["id"], 0) / 8)
            if own["food"] == 0:
                invite(p["id"], "RequestFood", need=own["hunger"] // 2, appeal=50, caution=-(own["caution"] // 3), trust=t)
            if own["food"] >= 2 and p["asking_food"]:
                invite(p["id"], "OfferFood", generosity=own["generosity"], own_need=-(own["hunger"] // 2), trust=t)
            if deficit > 0 and stock >= 2:
                invite(p["id"], "GatherTogether", need=own["hunger"] // 2, reserve=deficit * 12, efficient_work=24, caution=-(own["caution"] // 5), trust=t)
    if view["incoming"]:
        alternative = max(c["score"] for c in result)
        result = []
        for invitation in view["incoming"]:
            i, k = invitation["id"], invitation["kind"]
            add({"Decline": {"invitation": i}}, own_alternative=alternative)
            t = int(trust.get(invitation["proposer"], 0) / 6)
            if k == "RequestFood" and own["food"] > 0:
                add({"Accept": {"invitation": i}}, generosity=own["generosity"], own_need=-(own["hunger"] // 2), reserve_cost=-max(0, own["reserve_goal"] - (own["food"] - 1)) * 12, trust=t)
            elif k == "OfferFood" and own["food"] < 1000:
                add({"Accept": {"invitation": i}}, need=own["hunger"] // 2, gift=40, trust=t)
            elif k == "GatherTogether" and stock >= 2:
                add({"Accept": {"invitation": i}}, need=own["hunger"] // 2, reserve=deficit * 12, efficient_work=30, caution=-(own["caution"] // 5), trust=t)
    result.sort(key=lambda c: action_key(c["action"]))
    return {"candidates": result, "selected": max(result, key=lambda c: c["score"])["action"]}


def reconstruct(initial, final, window=128, opportunity_samples=None):
    begin = initial["payload"]
    saved = final["payload"]
    state = saved["state"]
    assert initial["runtime"] == final["runtime"] == source()["runtime"]
    assert begin["state"]["config"] == state["config"]
    actors = {a["id"]: copy.deepcopy(a) for a in begin["characters"]}
    places = copy.deepcopy(begin["state"]["places"])
    ids = set(actors)
    history = state["history"]
    jobs, open_jobs, offers = {}, {}, {}
    consumed = 0
    trajectories = {i: {"initial": copy.deepcopy(a), "events": [], "decision_records": [], "memory_evictions": [], "hunger_area": 0, "busy_ticks": 0, "high_hunger_first64": None} for i, a in actors.items()}
    relations = {(a, b): {"from": a, "to": b, "initial_trust": 0, "updates": [], "encounters": [], "score_inputs": []} for a in ids for b in ids if a != b}
    windows = [dict(start=t, end=min(t + window, state["tick"] + 1), counts=collections.Counter(), active=set()) for t in range(0, state["tick"] + 1, window)]
    snapshots = []
    first = {"source_exhaustion": None, "all_food_exhaustion": None, "no_meals64": None, "no_transfers64": None}
    last_meal = last_transfer = 0
    previous_tick = 0
    high = collections.Counter()
    repeated = {i: [None, 0] for i in ids}
    constraint_witnesses = collections.defaultdict(list)
    score_links = []
    evictions = 0

    def remember(actor, other, record, kind, valence):
        nonlocal evictions
        a = actors[actor]
        if other is not None:
            rel = next((r for r in a["relationships"] if r["other"] == other), None)
            old = rel["trust"] if rel else 0
            new = max(-100, min(100, old + valence))
            if rel:
                rel.update(trust=new, receipt=record["id"])
            else:
                if len(a["relationships"]) == 32:
                    a["relationships"].pop(0)
                a["relationships"].append({"other": other, "trust": new, "receipt": record["id"]})
            pair = relations[actor, other]
            pair["encounters"].append({"record": record["id"], "tick": record["tick"], "kind": kind, "valence": valence})
            if old != new:
                pair["updates"].append({"record": record["id"], "tick": record["tick"], "before": old, "after": new, "valence": valence})
        if len(a["memories"]) == 16:
            lost = a["memories"].pop(0)
            trajectories[actor]["memory_evictions"].append({"at": record["id"], "lost_receipt": lost["receipt"], "lost_other": lost["other"]})
            evictions += 1
        a["memories"].append({"receipt": record["id"], "tick": record["tick"], "other": other, "kind": kind, "valence": valence})

    def sample(tick):
        stocks = sum(p["food"] for p in places.values())
        owned = sum(a["food"] for a in actors.values())
        assert stocks + owned + consumed == state["initial_food"], ("food balance", tick)
        if stocks == 0 and first["source_exhaustion"] is None:
            first["source_exhaustion"] = tick
        if stocks + owned == 0 and first["all_food_exhaustion"] is None:
            first["all_food_exhaustion"] = tick
        for key, last in (("no_meals64", last_meal), ("no_transfers64", last_transfer)):
            if tick - last >= 64 and first[key] is None:
                first[key] = tick
        w = windows[tick // window]
        busy = {i for j in open_jobs.values() for i in j["participants"]}
        w["active"].update(busy)
        if opportunity_samples is not None:
            opportunity_samples.append({"tick": tick, "source_food": stocks, "owned_food": owned,
                "source_food_by_place": {key: p["food"] for key, p in places.items()},
                "free_actors": sorted(ids - busy),
                "free_actors_at_positive_gather_site": sorted(i for i, a in actors.items()
                    if i not in busy and a["place"] != 0 and a["food"] < 1000
                    and state["config"]["horizon"] - tick >= 3 and places[str(a["place"])]["food"] > 0)})
        for i, a in actors.items():
            trajectories[i]["hunger_area"] += a["hunger"]
            trajectories[i]["busy_ticks"] += i in busy
            high[i] = high[i] + 1 if a["hunger"] >= 90 else 0
            if high[i] >= 64 and trajectories[i]["high_hunger_first64"] is None:
                trajectories[i]["high_hunger_first64"] = tick
            w["counts"]["committed_actor_ticks"] += i in busy
        if tick % window == 0 or tick == state["tick"]:
            snapshots.append({"tick": tick, "sources": stocks, "consumed": consumed,
                              "owned": {str(i): a["food"] for i, a in actors.items()},
                              "hunger": {str(i): a["hunger"] for i, a in actors.items()},
                              "place": {str(i): a["place"] for i, a in actors.items()}})

    for index, r in enumerate(history):
        tick, actor = r["tick"], r["actor"]
        assert r["id"] == index and previous_tick <= tick <= state["tick"]
        assert actor in ids and (r["cause"] is None or 0 <= r["cause"] < index)
        while previous_tick < tick:
            sample(previous_tick)
            previous_tick += 1
            offers = {}  # invitations are available only at their delivery boundary
        name, v = variant(r["kind"])
        w = windows[tick // window]
        w["counts"][name] += 1
        trajectories[actor]["events"].append(index)
        if name == "Observation":
            b = v["belief"]
            assert b == {"place": actors[actor]["place"], "stock": places[str(actors[actor]["place"])]["food"], "observed_at": tick, "receipt": index}
            assert not any(actor in j["participants"] and variant(j["work"])[0] == "Travel" for j in open_jobs.values())
            beliefs = actors[actor]["beliefs"]
            old = next((j for j, item in enumerate(beliefs) if item["place"] == b["place"]), None)
            if old is None:
                if len(beliefs) == 8:
                    beliefs.pop(0)
                beliefs.append(copy.deepcopy(b))
            else:
                beliefs[old] = copy.deepcopy(b)
        elif name == "Pressure":
            assert tick % 4 == 0 and v == {"before": actors[actor]["hunger"], "after": min(100, actors[actor]["hunger"] + 3)}
            actors[actor]["hunger"] = v["after"]
        elif name == "Decision":
            view = v["view"]
            assert view["own"] == actors[actor], ("own input mismatch", index)
            assert view["tick"] == tick and view["remaining"] == state["config"]["horizon"] - tick
            assert set(view) == {"tick", "remaining", "own", "neighbors", "people", "incoming"}
            assert view["neighbors"] == places[str(actors[actor]["place"])]["neighbors"]
            busy = {i for j in open_jobs.values() for i in j["participants"]}
            traveling = {i for j in open_jobs.values() if variant(j["work"])[0] == "Travel" for i in j["participants"]}
            assert actor not in busy
            people = [{"id": i, "available": i not in busy, "asking_food": bool(a["signal"] and a["signal"]["asking_food"] and tick - a["signal"]["tick"] <= 12)} for i, a in sorted(actors.items()) if i != actor and i not in traveling and a["place"] == actors[actor]["place"]]
            assert view["people"] == people, ("public people", index)
            assert view["incoming"] == [o for o in offers.values() if o["recipient"] == actor], ("incoming", index)
            assert v["controller"] == "utility/v1" and choices(view) == v["choice"], ("local choice", index)
            trajectories[actor]["decision_records"].append(index)
            selected = v["choice"]["selected"]
            key = canonical(selected).decode()
            repeated[actor] = [key, repeated[actor][1] + 1 if repeated[actor][0] == key else 1]
            labels = []
            if repeated[actor][1] == 8:
                labels.append("repetition8")
            if sum(p["food"] for p in places.values()) == 0:
                labels.append("resource_limited")
            local = next((b for b in actors[actor]["beliefs"] if b["place"] == actors[actor]["place"]), None)
            if local and local["stock"] != places[str(local["place"])]["food"]:
                labels.append("stale_local_information")
            if view["remaining"] < 3:
                labels.append("endpoint_scheduling")
            if all(c["score"] < 0 or c["action"] == "Wait" for c in v["choice"]["candidates"]):
                labels.append("no_nonnegative_action_beyond_wait")
            for label in labels:
                w["counts"][label] += 1
                if len(constraint_witnesses[label]) < 12:
                    constraint_witnesses[label].append({"record": index, "tick": tick, "actor": actor, "selected": selected, "objective_source_food": sum(p["food"] for p in places.values()), "local_belief": copy.deepcopy(local), "candidate_scores": [{"action": c["action"], "score": c["score"]} for c in v["choice"]["candidates"]]})
            for c in v["choice"]["candidates"]:
                k, fields = variant(c["action"])
                other = fields["to"] if k == "Invite" else offers[fields["invitation"]]["proposer"] if k in ("Accept", "Decline") else None
                if other is not None and c["terms"].get("trust", 0):
                    rel = next(r for r in actors[actor]["relationships"] if r["other"] == other)
                    link = {"decision": index, "tick": tick, "receipt": rel["receipt"], "trust": rel["trust"], "term": c["terms"]["trust"], "candidate": c["action"], "selected": c["action"] == selected, "episode_still_retained": rel["receipt"] in {m["receipt"] for m in actors[actor]["memories"]}}
                    relations[actor, other]["score_inputs"].append(link)
                    score_links.append(link)
            w["counts"]["selected:" + variant(selected)[0]] += 1
        elif name == "Started":
            j = v["commitment"]
            assert j["id"] == len(jobs) and j["start"] == tick and j["cause"] == r["cause"]
            assert all(i in ids for i in j["participants"]) and len(set(j["participants"])) == len(j["participants"])
            assert not any(set(j["participants"]) & set(old["participants"]) for old in open_jobs.values())
            assert variant(history[j["cause"]]["kind"])[0] == "Decision"
            k, fields = variant(j["work"])
            assert j["due"] == tick + (3 if k == "Gather" else 2 if k in ("Travel", "JointGather") else 1)
            if k == "Send" and fields["kind"] == "RequestFood":
                actors[j["participants"][0]]["signal"] = {"tick": tick, "asking_food": True}
            _, decision = variant(history[j["cause"]]["kind"])
            initiator = history[j["cause"]]["actor"]
            selected_kind, selected_fields = variant(decision["choice"]["selected"])
            own = actors[initiator]
            remaining = state["config"]["horizon"] - tick
            busy_before_start = {i for old in open_jobs.values() for i in old["participants"]}
            expected_participants = [initiator]
            if selected_kind in ("Eat", "Gather"):
                expected_work = selected_kind
                assert (own["food"] > 0 and remaining >= 1) if selected_kind == "Eat" else (own["place"] != 0 and own["food"] < 1000 and remaining >= 3)
            elif selected_kind == "Travel":
                expected_work = {"Travel": selected_fields}
                assert selected_fields["to"] in places[str(own["place"])]["neighbors"] and remaining >= 2
            elif selected_kind == "Invite":
                expected_work = {"Send": selected_fields}
                recipient = actors[selected_fields["to"]]
                assert recipient["id"] != initiator and recipient["id"] not in busy_before_start and recipient["place"] == own["place"] and remaining >= 3
                assert selected_fields["kind"] != "OfferFood" or own["food"] > 0
            elif selected_kind in ("Accept", "Decline"):
                invitation = jobs[selected_fields["invitation"]]
                sender = invitation["participants"][0]
                _, sent = variant(invitation["work"])
                assert sent["to"] == initiator
                assert remaining >= 1
                if selected_kind == "Decline":
                    expected_work = "Reply"
                else:
                    assert selected_fields["invitation"] in offers
                    assert sender not in busy_before_start and actors[sender]["place"] == own["place"] == invitation["place"]
                    if sent["kind"] == "GatherTogether":
                        assert remaining >= 2 and own["place"] != 0 and own["food"] < 1000 and actors[sender]["food"] < 1000
                    elif sent["kind"] == "RequestFood":
                        assert own["food"] > 0 and actors[sender]["food"] < 1000
                    else:
                        assert sent["kind"] == "OfferFood" and actors[sender]["food"] > 0 and own["food"] < 1000
                    expected_participants.append(sender)
                    expected_work = "JointGather" if sent["kind"] == "GatherTogether" else {"Transfer": {"donor": initiator if sent["kind"] == "RequestFood" else sender, "receiver": sender if sent["kind"] == "RequestFood" else initiator}}
            else:
                raise AssertionError("Wait cannot start work")
            assert j["work"] == expected_work and j["participants"] == sorted(expected_participants) and j["place"] == actors[initiator]["place"], ("admitted work differs from decision", index)
            if selected_kind == "Accept":
                offers.pop(selected_fields["invitation"], None)
            jobs[j["id"]] = j
            open_jobs[j["id"]] = j
            w["active"].update(j["participants"])
            for i in j["participants"]:
                if i != actor:
                    trajectories[i]["events"].append(index)
        elif name == "Finished":
            j = open_jobs.pop(v["commitment"])
            assert j["due"] == tick and j["cause"] == r["cause"]
            k, fields = variant(j["work"])
            owner = j["participants"][0]
            units = 0
            if k == "Eat":
                if actors[owner]["food"]:
                    actors[owner]["food"] -= 1
                    actors[owner]["hunger"] = max(0, actors[owner]["hunger"] - 35)
                    consumed += 1; units = 1; outcome = "ate"; last_meal = tick
                else:
                    outcome = "no_food"
            elif k in ("Gather", "JointGather"):
                required = len(j["participants"])
                p = places[str(j["place"])]
                if p["food"] >= required:
                    p["food"] -= required
                    for i in j["participants"]:
                        actors[i]["food"] += 1
                    units = required; outcome = "gathered_together" if required == 2 else "gathered"
                else:
                    outcome = "depleted"
            elif k == "Travel":
                actors[owner]["place"] = fields["to"]; outcome = "arrived"
            elif k == "Transfer":
                if actors[fields["donor"]]["food"]:
                    actors[fields["donor"]]["food"] -= 1
                    actors[fields["receiver"]]["food"] += 1
                    units = 1; outcome = "shared_food"; last_transfer = tick
                else:
                    outcome = "transfer_failed"
            elif k == "Send":
                outcome = "invitation_delivered"
                offers[j["id"]] = {"id": j["id"], "proposer": owner, "recipient": fields["to"], "kind": fields["kind"], "place": j["place"], "cause": index}
            else:
                assert k == "Reply"; outcome = "replied"
            assert (v["outcome"], v["units"]) == (outcome, units), ("physical outcome", index)
            w["counts"][outcome] += 1
            for i in j["participants"]:
                other = next((p for p in j["participants"] if p != i), None)
                remember(i, other, r, outcome, 8 if units > 0 and other is not None else 0)
                if i != actor:
                    trajectories[i]["events"].append(index)
        elif name == "Refused":
            j = jobs[v["invitation"]]
            k, fields = variant(j["work"])
            assert k == "Send" and actor == fields["to"]
            explicit = v["reason"] == "declined"
            if explicit:
                decision_kind, decision = variant(history[r["cause"]]["kind"])
                assert decision_kind == "Decision" and decision["choice"]["selected"] == {"Decline": {"invitation": v["invitation"]}}
            remember(j["participants"][0], actor, r, v["reason"], -4 if explicit else 0)
            if explicit:
                remember(actor, j["participants"][0], r, "declined", 0)
            trajectories[j["participants"][0]]["events"].append(index)
            offers.pop(v["invitation"], None)
        elif name == "Rejected":
            cause_name, d = variant(history[r["cause"]]["kind"])
            assert cause_name == "Decision" and d["choice"]["selected"] == v["action"]
        else:
            raise AssertionError(name)
    while previous_tick <= state["tick"]:
        sample(previous_tick); previous_tick += 1
    assert sorted(actors.values(), key=lambda a: a["id"]) == saved["characters"], "terminal cognition/physical state differs"
    assert places == state["places"] and consumed == state["consumed"] and open_jobs == {int(k): v for k, v in state["commitments"].items()}
    assert state["random"]["state"] == (begin["state"]["random"]["state"] + state["tick"] * 0x9e3779b97f4a7c15) % 2**64
    for i, trajectory in trajectories.items():
        trajectory["terminal"] = actors[i]
        trajectory["events"] = sorted(set(trajectory["events"]))
    for pair in relations.values():
        relation = next((r for r in actors[pair["from"]]["relationships"] if r["other"] == pair["to"]), None)
        pair["terminal_trust"] = relation["trust"] if relation else 0
    for w in windows:
        w["counts"] = dict(sorted(w["counts"].items()))
        w["active"] = sorted(w["active"])
        w["idle"] = sorted(ids - set(w["active"]))
    return {"schema": "settlement-v2-analysis/v1", "config": state["config"], "runtime": final["runtime"],
            "records": len(history), "first": first, "windows": windows, "resource_timeline": snapshots,
            "individuals": {str(k): v for k, v in trajectories.items()}, "directed_relationships": list(relations.values()),
            "constraints": dict(constraint_witnesses), "memory_evictions": evictions,
            "score_links": len(score_links), "score_links_after_episode_eviction": sum(not s["episode_still_retained"] for s in score_links),
            "food_balance": {"initial": state["initial_food"], "consumed": consumed, "sources": sum(p["food"] for p in places.values()), "owned": sum(a["food"] for a in actors.values())},
            "limits": "Trust terms are actual scoring contributions, not demonstrated changed choices or invented counterfactual outcomes; witness lists cap12 per constraint; all records remain in authoritative evidence/index."}


def load_gzip(path):
    raw = gzip.decompress(Path(path).read_bytes())
    v = json.loads(raw)
    assert v["schema"] == "eldoria-settlement-checkpoint/v1" and v["rules"] == "eldoria-settlement-rules/v1"
    assert v["runtime"] == source()["runtime"], "incompatible runtime"
    assert v["checksum"] == sha(canonical([v[k] for k in ("schema", "rules", "runtime", "payload")]))
    return v
