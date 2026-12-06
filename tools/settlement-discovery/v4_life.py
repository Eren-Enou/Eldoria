"""Checked V2 life/network presentation reuse for verified V4 histories."""
import types
from v4_support import DOC,canonical,sha,write_new,v2_text,replace_once,reverse_check,runtime
from v4_campaign import guard


def summarize(folder):
    guard();original=v2_text('summarize.py');text=original;edits=[]
    for old,new in [('from analysis import load_gzip, variant','from analysis import variant\nfrom v4_support import load as load_gzip'),
        ('cid = world["id"]','cid = world["config"]["id"]'),
        ('"settlement-v2-life-network-summary/v1"','"settlement-v4-life-network-summary/v1"'),('source()["runtime"]',repr(runtime()))]:
        text=replace_once(text,old,new,edits)
    reverse_check(original,text,edits)
    module=types.ModuleType('settlement_v4_life');exec(compile(text,'<checked-v4-life-summary>','exec'),module.__dict__)
    result=module.summarize(folder,folder);checked=0
    for w in result['worlds'].values():
        people=w['individuals'];assert sum(p['counts'].get('food_given',0) for p in people.values())==sum(p['counts'].get('food_received',0) for p in people.values())
        for p in people.values():
            c=p['counts']
            assert p['initial']['food']+c.get('gathered',0)+c.get('gathered_together',0)+c.get('food_received',0)-c.get('food_given',0)-c.get('ate',0)==p['terminal']['food']
            checked+=1
    result['presentation_transport']={'substitutions':4,'reverse_exact':True,'original_lf_sha256':sha(original.encode()),'per_actor_balances_checked':checked}
    return result


if __name__=='__main__':write_new(DOC/'life-network.json',summarize(DOC/'campaign'))
