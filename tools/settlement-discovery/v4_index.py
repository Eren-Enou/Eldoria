"""Versioned observer namespace; policy identity never enters actor information."""
import types
from v4_support import v2_text,replace_once,reverse_check


def adapter():
    original=v2_text('history_index.py');text=original;edits=[]
    text=replace_once(text,'SCHEMA = "settlement-observation-index/v1"','SCHEMA = "settlement-discovery-observation-index/v1"',edits)
    text=replace_once(text,'p["state"]["initial_food"]]))','p["state"]["initial_food"],p["state"]["environment"]["mode"],p["state"]["policy"]]))',edits)
    old='"eldoria-observer-prefix/v1"';new='"eldoria-discovery-observer-prefix/v1"'
    assert text.count(old)==2;text=text.replace(old,new)
    reverse_check(original,text.replace(new,old),edits)
    module=types.ModuleType('settlement_v4_index');exec(compile(text,'<checked-v4-index>','exec'),module.__dict__)
    return module
