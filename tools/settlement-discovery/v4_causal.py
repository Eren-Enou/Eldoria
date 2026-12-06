"""Observer-only chain extraction; keep scoring, travel, sensing and nutrition separate."""
import collections
import copy
from v4_reader import choose,fixed_choices


def analyze(final,analysis):
    history=final['payload']['state']['history'];mode=final['payload']['state']['policy']
    jobs={};decisions={};journeys=[];active_visit={};counts=collections.Counter();by_actor=collections.defaultdict(collections.Counter)
    for r in history:
        kind=r['kind'];actor=r['actor'];tick=r['tick']
        if 'Decision' in kind:
            d=kind['Decision'];v=d['view'];decisions[r['id']]=r
            fixed=fixed_choices(v);alt=choose(v,'Investigate')
            changed=alt!=fixed
            if changed:counts['counterfactual_score_changed_decisions']+=1
            if alt['selected']!=fixed['selected']:counts['counterfactual_changed_choice_decisions']+=1
            actual=d['choice'];selected=actual['selected']
            actual_credit=any(c['terms'].get('investigation',0)>0 for c in actual['candidates'])
            if actual_credit:counts['actual_credit_decisions']+=1
            if isinstance(selected,dict) and 'Travel' in selected:
                c=next(c for c in actual['candidates'] if c['action']==selected)
                investigative=c['terms'].get('investigation',0)>0 and fixed['selected']!=selected
                j={'decision':r['id'],'actor':actor,'tick':tick,'from':v['own']['place'],'destination':selected['Travel']['to'],
                   'investigative':investigative,'scored':c['terms'].get('investigation',0)>0,'credit':c['terms'].get('investigation',0),
                   'fixed_same_view_selected':fixed['selected'],'before_belief':next((b for b in v['own']['beliefs'] if b['place']==selected['Travel']['to']),None),
                   'started':None,'arrival':None,'observations':[],'later_uses':[],'information_dependent_choices':0,'first_information_dependent_choice':None,'gather_completions':[],'meals':[],'transfer_receipts':[], 'next_departure':None}
                journeys.append(j)
                if actor in active_visit:active_visit[actor]['next_departure']=r['id']
                active_visit.pop(actor,None)
            visit=active_visit.get(actor)
            if visit is not None:
                known_receipts={o['record'] for o in visit['observations']}
                used=next((b for b in v['own']['beliefs'] if b['place']==visit['destination'] and b['receipt'] in known_receipts),None)
                if used is not None:
                    if len(visit['later_uses'])<24:visit['later_uses'].append({'decision':r['id'],'tick':tick,'observation':used['receipt'],'selected':selected})
                    old_view=copy.deepcopy(v)
                    beliefs=old_view['own']['beliefs'];at=next(i for i,b in enumerate(beliefs) if b['place']==visit['destination'])
                    if visit['before_belief'] is None:beliefs.pop(at)
                    else:beliefs[at]=copy.deepcopy(visit['before_belief'])
                    without=choose(old_view,mode)['selected']
                    if without!=selected:
                        visit['information_dependent_choices']+=1
                        if visit['first_information_dependent_choice'] is None:
                            visit['first_information_dependent_choice']={'decision':r['id'],'tick':tick,'observation':used['receipt'],'actual':selected,'with_pretrip_belief':without}
        elif 'Started' in kind:
            job=kind['Started']['commitment'];jobs[job['id']]=job
            if isinstance(job['work'],dict) and 'Travel' in job['work']:
                j=next(j for j in reversed(journeys) if j['decision']==job['cause'])
                j['started']={'record':r['id'],'job':job['id'],'start':job['start'],'due':job['due']}
                assert job['due']-job['start']==2
        elif 'Finished' in kind:
            f=kind['Finished'];job=jobs[f['commitment']]
            if isinstance(job['work'],dict) and 'Travel' in job['work']:
                j=next(j for j in reversed(journeys) if j['decision']==job['cause'])
                j['arrival']={'record':r['id'],'tick':tick};active_visit[actor]=j
                counts['completed_travel']+=1;counts['occupied_travel_ticks']+=2
                by_actor[actor]['travel_ticks']+=2
                if j['investigative']:counts['completed_investigative_travel']+=1;by_actor[actor]['investigative_travel']+=1
            elif f['outcome'] in ['gathered','gathered_together']:
                for participant in job['participants']:
                    visit=active_visit.get(participant)
                    if visit is not None:
                        visit['gather_completions'].append({'record':r['id'],'tick':tick,'decision':job['cause'],'outcome':f['outcome'],'owned_units':1})
            elif f['outcome']=='ate':
                visit=active_visit.get(actor)
                if visit is not None:visit['meals'].append({'record':r['id'],'tick':tick,'after_gather':bool(visit['gather_completions']),'received_transfer_since_arrival':bool(visit['transfer_receipts'])})
            elif f['outcome']=='shared_food':
                receiver=job['work']['Transfer']['receiver'];visit=active_visit.get(receiver)
                if visit is not None:visit['transfer_receipts'].append(r['id'])
        elif 'Observation' in kind:
            visit=active_visit.get(actor);b=kind['Observation']['belief']
            if visit is not None:
                assert b['place']==visit['destination']
                visit['observations'].append({'record':r['id'],'tick':tick,'stock':b['stock'],'cause':r['cause']})
    for j in journeys:
        if j['arrival'] is None:counts['uncompleted_selected_travel']+=1
        if not j['investigative']:continue
        counts['investigative_selected_travel']+=1
        if j['observations']:
            first=j['observations'][0]
            assert first['cause']==j['arrival']['record'] and first['tick']==j['arrival']['tick']
            counts['investigative_observed_arrivals']+=1
            counts['investigative_discovered_positive' if first['stock']>0 else 'investigative_found_empty']+=1
        if j['later_uses']:counts['investigative_later_receipt_use']+=1
        if j['information_dependent_choices']:counts['investigative_visit_with_information_dependent_choice']+=1
        if j['gather_completions']:counts['investigative_visit_with_gather']+=1
        else:counts['investigative_visit_without_gather']+=1
        if any(m['after_gather'] for m in j['meals']):counts['investigative_visit_with_meal_after_gather']+=1
        counts['investigative_gathered_units']+=sum(g['owned_units'] for g in j['gather_completions'])
    world_counts=collections.Counter()
    for w in analysis['windows']:world_counts.update(w['counts'])
    return {'schema':'settlement-v4-causal-chains/v1','policy':mode,'counts':dict(counts),'journeys':journeys,
        'actor_travel':{str(i):dict(c) for i,c in by_actor.items()},'world_counts':dict(world_counts),
        'meaning':'Fixed counterfactual is the registered scorer on the same recorded local view, not a replayed alternate future. Journey links use actual IDs. Later receipt use can follow a legitimate refresh. Gather/meal in a visit supports material use; it does not assign fungible units or prove matched causal benefit. Full owned-state/physics reconstruction runs separately.'}
