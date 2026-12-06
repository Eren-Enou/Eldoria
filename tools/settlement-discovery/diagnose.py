"""Gate A: read-only diagnosis of sealed V3 histories, no intervention or native run."""
import argparse
import collections
import gzip
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/'tools/settlement-renewal'))
from support import canonical, sha, write_new

DOC = ROOT/'docs/development/settlement-v4'
V3 = ROOT/'docs/development/settlement-v3'


def labels(stock, belief, tick, selected, destination):
    """Observer-only distinctions; overlapping labels, never a policy input."""
    result = []
    if stock > 0 and (belief is None or belief['stock'] == 0): result.append('A_available_not_known')
    if stock > 0 and belief is not None and belief['stock'] > 0 and selected != {'Travel': {'to': destination}}: result.append('B_known_available_other_choice')
    if stock == 0 and belief is not None and belief['stock'] > 0: result.append('C_positive_belief_depleted')
    if belief is None: result.append('D_unknown_retained')
    if belief is not None and belief['stock'] == 0 and tick-belief['observed_at'] >= 64: result.append('E_old_zero')
    return result


def source_guard():
    manifest = json.loads((V3/'artifact-manifest.json').read_bytes())['files']
    count = 0
    for name, entry in manifest.items():
        if name.startswith(('docs/development/settlement-v3', 'products/settlement-renewal/', 'tools/settlement-renewal/', 'tools/settlement-renewal-r1/')):
            data = (ROOT/name).read_bytes()
            if entry['mode']=='lf': data=data.replace(b'\r\n',b'\n')
            assert len(data)==entry['bytes'] and sha(data)==entry['sha256'],name
            count += 1
    return count


def case(world, output):
    cid=world['config']['id']; entry=world['archives']['final']
    data=(V3/'campaign-r1'/entry['file']).read_bytes()
    assert sha(data)==entry['gzip_sha256']
    raw=gzip.decompress(data); assert sha(raw)==entry['raw_sha256']
    final=json.loads(raw); del data,raw
    raw=gzip.decompress((V3/'campaign-r1'/(cid+'-analysis.json.gz')).read_bytes())
    assert sha(raw)==world['analysis_raw_sha256']
    analysis=json.loads(raw); del raw
    boundaries={b['tick']:b for b in analysis['ecology']['boundaries']}
    counts=collections.Counter(); strata=collections.Counter(); witnesses=collections.defaultdict(list)
    jobs={}; prior_arrivals=collections.Counter(); last_arrival={}; followups={}
    decisions=0; travel_candidates=0
    for r in final['payload']['state']['history']:
        kind=r['kind']; tick=r['tick']; actor=r['actor']
        if 'Started' in kind:
            j=kind['Started']['commitment']; jobs[j['id']]=j
        elif 'Finished' in kind:
            j=jobs[kind['Finished']['commitment']]
            if isinstance(j['work'],dict) and 'Travel' in j['work']:
                assert j['due']-j['start']==2
                prior_arrivals[actor]+=1; last_arrival[actor]={'record':r['id'],'tick':tick,'destination':j['work']['Travel']['to']}
                followups[r['id']]={'arrival':last_arrival[actor], 'actor':actor,'observed':None,'first_later_decision':None,'first_later_gather':None}
        elif 'Observation' in kind:
            last=last_arrival.get(actor)
            if last is not None and followups[last['record']]['observed'] is None:
                followups[last['record']]['observed']={'record':r['id'],'tick':tick,**kind['Observation']['belief']}
        elif 'Decision' in kind:
            decisions+=1; d=kind['Decision']; v=d['view']; own=v['own']; selected=d['choice']['selected']
            last=last_arrival.get(actor)
            if last is not None:
                f=followups[last['record']]
                if f['first_later_decision'] is None: f['first_later_decision']={'record':r['id'],'tick':tick,'selected':selected}
                if selected=='Gather' and f['first_later_gather'] is None: f['first_later_gather']={'record':r['id'],'tick':tick}
            hungry=own['hunger']>=60 and own['food']<own['reserve_goal']
            if hungry:counts['inadequate_decisions']+=1
            counts['enough_food_decisions']+=own['food']>=own['reserve_goal']
            counts['memory_full_decisions']+=len(own['memories'])==16
            retained_arrivals=sum(m['kind']=='arrived' for m in own['memories'])
            counts['prior_arrival_but_no_retained_arrival_decisions']+=prior_arrivals[actor]>0 and retained_arrivals==0
            for to in v['neighbors']:
                belief=next((b for b in own['beliefs'] if b['place']==to),None)
                stock=boundaries[tick]['source_food_by_place'][str(to)]
                action={'Travel':{'to':to}}
                c=next((c for c in d['choice']['candidates'] if c['action']==action),None)
                age=None if belief is None else tick-belief['observed_at']
                state='unknown' if age is None else 'recent_0_7' if age<8 else 'intermediate_8_63' if age<64 else 'old_64_plus'
                strata[state]+=1
                if c is not None:travel_candidates+=1
                tags=labels(stock,belief,tick,selected,to)
                if hungry:
                    for tag in tags:counts[tag]+=1
                if c is not None and c['score']<=0 and stock>0 and hungry:tags.append('legal_available_nonpositive_travel')
                if v['remaining']<2: tags.append('F_insufficient_horizon')
                if belief is not None and belief['stock']==0 and stock==0 and age>=64:tags.append('old_zero_remains_correct')
                if belief is None and stock==0:tags.append('unknown_empty')
                if c is not None and c['score']>0 and selected!=action:tags.append('positive_travel_loses_competition')
                for tag in tags: counts['all:'+tag]+=1
                if hungry:
                    for tag in tags:
                        if len(witnesses[tag])<3:
                            witnesses[tag].append({'record':r['id'],'tick':tick,'actor':actor,'place':own['place'],'destination':to,'actual_stock':stock,
                                'hunger':own['hunger'],'food':own['food'],'reserve_goal':own['reserve_goal'],'belief':belief,'age':age,
                                'remaining':v['remaining'],'travel':c,'selected':selected,'candidates':d['choice']['candidates'],
                                'incoming':bool(v['incoming']),'observer_prior_arrivals':prior_arrivals[actor],'retained_arrival_episodes':retained_arrivals})
                counts['hungry_unknown_empty']+=hungry and belief is None and stock==0
                counts['hungry_old_zero_correct']+=hungry and belief is not None and belief['stock']==0 and stock==0 and age>=64
                counts['hungry_legal_available_nonpositive_travel']+=hungry and c is not None and c['score']<=0 and stock>0
                counts['hungry_positive_travel_loses']+=hungry and c is not None and c['score']>0 and selected!=action
    blocked=sum(len(set(analysis['individuals'])-set(map(str,b['free_actors']))) for b in boundaries.values())
    journeys=list(followups.values())
    result={'id':cid,'config':world['config'],'decisions':decisions,'travel_candidates':travel_candidates,'counts':dict(counts),'observation_age_bins':dict(strata),
        'F_committed_actor_boundaries':blocked,'memory_evictions':analysis['memory_evictions'],'arrivals':sum(prior_arrivals.values()),
        'arrival_positive':sum(f['observed'] is not None and f['observed']['stock']>0 for f in journeys),
        'arrival_empty':sum(f['observed'] is not None and f['observed']['stock']==0 for f in journeys),
        'arrival_observed_without_later_gather':sum(f['observed'] is not None and f['first_later_gather'] is None for f in journeys),
        'journey_witnesses':journeys[:12], 'witnesses':dict(witnesses),'final_checkpoint_raw_sha256':entry['raw_sha256'],'analysis_raw_sha256':world['analysis_raw_sha256']}
    write_new(output/(cid+'.json'),result)
    print(cid,'diagnosis PASS',counts['hungry_legal_available_nonpositive_travel'],flush=True)


def main(output):
    bindings=source_guard(); output.mkdir(parents=True)
    receipt=json.loads((V3/'campaign-r1/receipt.json').read_bytes()); results=[]
    for w in receipt['worlds']:
        subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--case',w['config']['id'],'--output',str(output)],check=True)
        results.append(json.loads((output/(w['config']['id']+'.json')).read_bytes()))
    total=collections.Counter()
    for r in results:total.update(r['counts'])
    assert source_guard()==bindings
    write_new(output/'receipt.json',{'schema':'settlement-v4-gate-a-diagnosis/v1','baseline':'b5eaa51b40c9ac23dd6407f0f6e69eae1a01439e','sealed_v3_bindings':bindings,'worlds':results,'counts':dict(total),
        'meaning':'Read-only observer diagnosis. Hunger>=60 and food<reserve_goal defines inadequate diagnostic decisions. Old>=64 is descriptive, not an intervention rule. A-E overlap; F reports committed actor boundaries and horizon cases separately. Public routes and two-tick travel stay unchanged. Prior trips in observer history are distinguished from retained arrived episodes. No counterfactual trip or nutrient benefit asserted.'})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--case');a=p.parse_args()
    if a.case:
        w=next(w for w in json.loads((V3/'campaign-r1/receipt.json').read_bytes())['worlds'] if w['config']['id']==a.case)
        case(w,a.output)
    else:main(a.output)
