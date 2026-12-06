"""Registered conjunction gate over actual new Fixed histories; no treatment execution."""
import collections
from v4_support import load,canonical,sha
from v4_reader import choose,fixed_choices


def world(final,analysis):
    assert final['payload']['state']['policy']=='Fixed'
    stocks={b['tick']:b['source_food_by_place'] for b in analysis['ecology']['boundaries']}
    counts=collections.Counter();witnesses={};jobs={};arrived={};visits=[]
    def add(label,r,extra=None):
        counts[label]+=1
        witnesses.setdefault(label,{'record':r['id'],'tick':r['tick'],'actor':r['actor'],**(extra or {})})
    for r in final['payload']['state']['history']:
        k=r['kind'];actor=r['actor']
        if 'Started' in k:jobs[k['Started']['commitment']['id']]=k['Started']['commitment']
        elif 'Finished' in k:
            f=k['Finished'];job=jobs[f['commitment']]
            if f['outcome']=='depleted':add('contention',r)
            if isinstance(job['work'],dict) and 'Travel' in job['work']:
                visit={'arrival':r['id'],'observed':False,'later_gather':False};visits.append(visit);arrived[actor]=visit
        elif 'Observation' in k and actor in arrived:arrived[actor]['observed']=True
        elif 'Decision' in k:
            d=k['Decision'];v=d['view'];own=v['own'];fixed=fixed_choices(v);alt=choose(v,'Investigate')
            assert canonical(fixed)==canonical(d['choice'])
            if actor in arrived and fixed['selected']=='Gather':arrived[actor]['later_gather']=True
            if own['food']>=own['reserve_goal']:add('enough_food',r)
            for to in v['neighbors']:
                b=next((b for b in own['beliefs'] if b['place']==to),None);actual=stocks[r['tick']][str(to)]
                if b is None and actual==0:add('unknown_empty',r,{'destination':to})
            changed=[c for c in alt['candidates'] if c['terms'].get('investigation',0)>0]
            if changed:add('score_changed',r)
            flipped=alt['selected']!=fixed['selected']
            if flipped:
                assert isinstance(alt['selected'],dict) and 'Travel' in alt['selected']
                to=alt['selected']['Travel']['to'];b=next((b for b in own['beliefs'] if b['place']==to),None)
                extra={'destination':to,'belief':b,'actual_stock':stocks[r['tick']][str(to)],'fixed':fixed['selected'],'investigate':alt['selected']}
                add('legal_flip',r,extra)
                if b is not None and b['stock']==0:
                    add('flip_stale_wrong' if extra['actual_stock']>0 else 'flip_old_zero_correct',r,extra)
            elif changed:add('high_opportunity_cost',r,{'fixed':fixed['selected'],'changed_travel':changed})
    counts['observed_arrival_without_later_gather']=sum(v['observed'] and not v['later_gather'] for v in visits)
    n=final['payload']['state']['config']['population']
    counts['committed_boundaries']=sum(n-len(b['free_actors']) for b in analysis['ecology']['boundaries'])
    return {'counts':dict(counts),'witnesses':witnesses}


def gate(worlds):
    total=collections.Counter();requirements={}
    for row in worlds:
        c=row['qualification']['counts'];cid=row['config']['id'];total.update(c)
        requirements[cid+':score_and_legal_flip']=c.get('score_changed',0)>0 and c.get('legal_flip',0)>0
        key='flip_stale_wrong' if row['config']['environment']=='Renewable' else 'flip_old_zero_correct'
        requirements[cid+':'+key]=c.get(key,0)>0
    for key in ['unknown_empty','high_opportunity_cost','contention','committed_boundaries','enough_food','observed_arrival_without_later_gather']:
        requirements['overall:'+key]=total[key]>0
    assert len(worlds)==18
    return {'schema':'settlement-v4-fixed-opportunity-gate/v1','GO':all(requirements.values()),'requirements':requirements,'counts':dict(total),'worlds':[{'config':w['config'],'qualification':w['qualification']} for w in worlds],
        'meaning':'Actual new Fixed decisions only; counterfactual registered local scores are eligibility evidence, not independent confirmation of a useful policy. All conditions conjunctive. Failure ends treatment permission; no retuning.'}
