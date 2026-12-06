"""Independent local investigative valuation over frozen V3 full causal reconstruction."""
import copy
import types

from v4_support import ROOT,canonical,runtime,v2_text,replace_once,reverse_check
from analysis import choices as fixed_choices,action_key


def credit(view,to):
    own=view['own']
    if view['incoming'] or own['food']!=0 or own['hunger']<60 or view['remaining']<6:return 0
    if any(b['place']==own['place'] and b['stock']>0 for b in own['beliefs']):return 0
    belief=next((b for b in own['beliefs'] if b['place']==to),None)
    if belief is None:units=8
    elif belief['stock']>0:units=0
    else:units=min(8,max(0,view['tick']-belief['observed_at'])//64)
    return max(0,units*16-8)


def choose(view,mode):
    result=fixed_choices(view)
    if mode=='Fixed' or view['incoming']:return result
    assert mode=='Investigate'
    for c in result['candidates']:
        if isinstance(c['action'],dict) and 'Travel' in c['action']:
            extra=credit(view,c['action']['Travel']['to'])
            if extra>0:
                c['terms']['investigation']=extra;c['terms']=dict(sorted(c['terms'].items()));c['score']+=extra
    result['candidates'].sort(key=lambda c:action_key(c['action']))
    result['selected']=max(result['candidates'],key=lambda c:c['score'])['action']
    return result


def parent_module(mode):
    original=(ROOT/'tools/settlement-renewal/reader.py').read_text(encoding='utf-8')
    parent=types.ModuleType('sealed_v3_reader_for_v4');exec(compile(original,'<sealed-v3-reader>','exec'),parent.__dict__)
    parent.runtime=runtime
    base=v2_text('analysis.py');edits=[]
    changed=replace_once(base,'v["controller"] == "utility/v1"','v["controller"] == EXPECTED_CONTROLLER',edits)
    reverse_check(base,changed,edits)
    parent.v2_text=lambda name:changed if name=='analysis.py' else v2_text(name)
    old=parent.adapted_reader
    def adapted(eco):
        module,count=old(eco)
        module.EXPECTED_CONTROLLER='utility/v1' if mode=='Fixed' else 'investigative-travel/v1'
        module.choices=lambda view:choose(view,mode)
        return module,count
    parent.adapted_reader=adapted
    return parent


def verify(initial,final):
    mode=final['payload']['state']['policy']
    assert mode==initial['payload']['state']['policy'] and mode in ['Fixed','Investigate']
    assert initial['schema']==final['schema']=='eldoria-settlement-discovery-checkpoint/v1'
    assert initial['rules']==final['rules']=='eldoria-settlement-discovery-rules/v1'
    result=parent_module(mode).verify(initial,final)
    result['schema']='settlement-v4-analysis/v1';result['policy']=mode
    result['controller_transport']={'controller_binding_substitutions':1,'reverse_exact':True,'other_v3_ledger_substitutions':5,'independent_integer_rule':True}
    return result
