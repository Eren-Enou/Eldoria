"""Explicit V3 index namespace; original V2 indices and notebook keys untouched."""
import types
from support import v2_text, replace_once, reverse_check


def adapter():
    original = v2_text("history_index.py")
    edits = []
    text = replace_once(original, 'SCHEMA = "settlement-observation-index/v1"', 'SCHEMA = "settlement-renewal-observation-index/v1"', edits)
    old = 'p["state"]["initial_food"]]))'
    text = replace_once(text, old, 'p["state"]["initial_food"], p["state"]["environment"]["mode"]]))', edits)
    # One in build and one in verification, both intentionally counted.
    old = '"eldoria-observer-prefix/v1"'
    assert text.count(old) == 2
    new = '"eldoria-renewal-observer-prefix/v1"'
    text = text.replace(old, new)
    reverse = text.replace(new, old)
    reverse_check(original, reverse, edits)
    module = types.ModuleType("settlement_v3_index")
    exec(compile(text, "counted-v2-index-transport", "exec"), module.__dict__)
    return module
