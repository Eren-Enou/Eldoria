"""Independent finite-input ecology plus counted reuse of the V2 full ledger."""
import copy
import types

from support import canonical, runtime, v2_text, replace_once, reverse_check


def initial_environment(mode, n):
    pools = {"Finite": (0, 0, 0), "Renewable": (32*n, 32*n, 32*n),
             "Limited": (2*n, 2*n, 2*n), "Exhausted": (0, 32*n, 32*n),
             "NoEnergy": (32*n, 32*n, 0), "NoWater": (32*n, 0, 32*n)}[mode]
    return {"mode": mode, "sites": {str(i): {"biomass": pools[0], "water": pools[1], "energy": pools[2], "started": 0, "produced": 0, "pending": None} for i in (1, 2)}}


class Ecology:
    def __init__(self, initial, final):
        self.config = final["payload"]["state"]["config"]
        self.env = initial_environment(final["payload"]["state"]["environment"]["mode"], self.config["population"])
        assert self.env == initial["payload"]["state"]["environment"]
        self.tick = 0
        self.queue = []
        self.events = []

    def produced(self):
        return sum(s["produced"] for s in self.env["sites"].values())

    def phase(self, tick, places, first):
        events = []
        for key, site in self.env["sites"].items():
            pending = site["pending"]
            if pending is not None and pending["due"] == tick:
                places[key]["food"] += 1
                site["produced"] += 1
                site["pending"] = None
                events.append({"place": int(key), "phase": "Produced", "conversion": pending})
            capacity = self.config["population"] * (7 if key == "1" else 4)
            assert 0 <= places[key]["food"] <= capacity
            if site["pending"] is None and places[key]["food"] < capacity and all(site[k] > 0 for k in ("biomass", "water", "energy")) and tick + 12 <= self.config["horizon"]:
                pending = {"start": tick, "due": tick+12, "start_record": first+len(events)}
                for k in ("biomass", "water", "energy"):
                    site[k] -= 1
                site["started"] += 1
                site["pending"] = pending
                events.append({"place": int(key), "phase": "Started", "conversion": copy.deepcopy(pending)})
        return events

    def before(self, tick, places, index):
        if tick == self.tick:
            return
        assert not self.queue, "missing ecological event before next boundary"
        for t in range(self.tick+1, tick):
            assert not self.phase(t, places, index), "omitted ecological boundary"
        self.tick = tick
        self.queue = self.phase(tick, places, index)

    def record(self, r):
        assert self.queue and r["actor"] is None
        event = self.queue.pop(0)
        cause = event["conversion"]["start_record"] if event["phase"] == "Produced" else None
        assert r["kind"] == {"Renewal": {"event": event}} and r["cause"] == cause
        self.events.append({"record": r["id"], "tick": r["tick"], **copy.deepcopy(event)})

    def finish(self, state, places):
        assert not self.queue
        for tick in range(self.tick+1, state["tick"]+1):
            assert not self.phase(tick, places, len(state["history"])), "missing ecological tail"
        assert self.env == state["environment"], "invalid remaining inputs/pending/production"
        original = initial_environment(self.env["mode"], self.config["population"])
        for key, s in self.env["sites"].items():
            assert s["started"] == s["produced"] + (s["pending"] is not None)
            for name in ("biomass", "water", "energy"):
                assert s[name] >= 0 and s[name] + s["started"] == original["sites"][key][name]


def adapted_reader(eco):
    original = v2_text("analysis.py")
    text = original
    edits = []
    def change(old, new):
        nonlocal text
        text = replace_once(text, old, new, edits)
    change('assert initial["runtime"] == final["runtime"] == source()["runtime"]', 'assert initial["runtime"] == final["runtime"] == NATIVE_RUNTIME')
    change('assert stocks + owned + consumed == state["initial_food"], ("food balance", tick)', 'assert stocks + owned + consumed == state["initial_food"] + ECO.produced(), ("food balance", tick)')
    change('assert actor in ids and (r["cause"] is None or 0 <= r["cause"] < index)', 'assert (actor is None or actor in ids) and (r["cause"] is None or 0 <= r["cause"] < index)')
    change('        name, v = variant(r["kind"])\n        w = windows', '        ECO.before(tick, places, index)\n        if actor is None:\n            ECO.record(r)\n            continue\n        assert not ECO.queue, "missing ecological prefix"\n        name, v = variant(r["kind"])\n        w = windows')
    change('    while previous_tick <= state["tick"]:', '    ECO.finish(state, places)\n    while previous_tick <= state["tick"]:')
    reverse_check(original, text, edits)
    module = types.ModuleType("settlement_v3_independent_ledger")
    module.__dict__.update(ECO=eco, NATIVE_RUNTIME=runtime())
    exec(compile(text, "counted-v2-ledger-transport", "exec"), module.__dict__)
    return module, len(edits)


def verify(initial, final):
    eco = Ecology(initial, final)
    module, changes = adapted_reader(eco)
    samples = []
    result = module.reconstruct(initial, final, opportunity_samples=samples)
    result["schema"] = "settlement-v3-analysis/v1"
    result["ecology"] = {"environment": eco.env, "events": eco.events, "boundaries": samples, "produced": eco.produced(), "reader_substitutions": changes, "reader_reverse_exact": True,
                         "external_inflow_after_init": 0, "input_recovery_rate": 0}
    result["food_balance"]["produced"] = eco.produced()
    remaining = result["food_balance"]["sources"] + result["food_balance"]["owned"]
    result["ecology"]["unused_produced_bounds"] = [max(0, eco.produced()-result["food_balance"]["consumed"]), min(eco.produced(), remaining)]
    return result
