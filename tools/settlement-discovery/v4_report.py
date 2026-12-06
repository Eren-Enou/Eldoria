"""Registered descriptive paired consequences; no treatment-driven policy changes."""
import argparse
import collections
import gzip
import json
from pathlib import Path
from v4_support import DOC,canonical,sha,write_new


def summarize(folder):
    receipt=json.loads((folder/'receipt.json').read_bytes());rows=[]
    for w in receipt['worlds']:
        cid=w['config']['id'];entries=[]
        for label in ['analysis','causal']:
            e=w[label];raw=gzip.decompress((folder/e['file']).read_bytes());assert sha(raw)==e['raw_sha256'];entries.append(json.loads(raw))
        a,c=entries
        row={'id':cid,'config':w['config'],'runtime':w['runtime'],'records':a['records'],'food_balance':a['food_balance'],'environment':a['ecology']['environment'],
            'unused_produced_bounds':a['ecology']['unused_produced_bounds'],'causal_counts':c['counts'],'world_counts':c['world_counts'],
            'hunger_sums':{i:p['hunger_area'] for i,p in a['individuals'].items()},'terminal_hunger':{i:p['terminal']['hunger'] for i,p in a['individuals'].items()},
            'terminal_food':{i:p['terminal']['food'] for i,p in a['individuals'].items()},'busy_boundary_samples':{i:p['busy_ticks'] for i,p in a['individuals'].items()},
            'memory_evictions':a['memory_evictions'],'directed_trust_updates':sum(len(p['updates']) for p in a['directed_relationships']),
            'nonzero_trust_score_terms':a['score_links'],'first_absences':a['first'],
            'first_investigative_trip':next((j for j in c['journeys'] if j['investigative']),None),
            'first_positive_investigative_trip':next((j for j in c['journeys'] if j['investigative'] and j['observations'] and j['observations'][0]['stock']>0),None),
            'first_empty_investigative_trip':next((j for j in c['journeys'] if j['investigative'] and j['observations'] and j['observations'][0]['stock']==0),None)}
        row['total_hunger_sum']=sum(row['hunger_sums'].values());rows.append(row)
    for row in rows:
        cfg=row['config'];fixed=next(r for r in rows if r['config']['policy']=='Fixed' and all(r['config'][k]==cfg[k] for k in ['population','seed','environment','horizon']))
        delta={i:v-fixed['hunger_sums'][i] for i,v in row['hunger_sums'].items()}
        keys=set(row['world_counts'])|set(fixed['world_counts'])
        row['paired_fixed']={'id':fixed['id'],'consumed_delta':row['food_balance']['consumed']-fixed['food_balance']['consumed'],
            'produced_delta':row['food_balance']['produced']-fixed['food_balance']['produced'],
            'hunger_sum_delta':row['total_hunger_sum']-fixed['total_hunger_sum'],'actor_hunger_deltas':delta,
            'actors_less_hunger':sum(v<0 for v in delta.values()),'actors_more_hunger':sum(v>0 for v in delta.values()),'actors_equal_hunger':sum(v==0 for v in delta.values()),
            'world_count_deltas':{k:row['world_counts'].get(k,0)-fixed['world_counts'].get(k,0) for k in sorted(keys)}}
    return {'schema':'settlement-v4-findings/v1','rows':rows,'definitions':'Matched population/seed/environment/horizon. Hunger summed at boundaries0..H. Investigative trip requires changed selected Travel versus Fixed on the same input, not just an increased score. Information-dependence probes preserve other fields at that later state and do not simulate an alternate history. Actual observation/receipt/gather/meal links remain separate. Food is fungible; no default adoption, calibrated value-of-information or universal benefit claim.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('campaign',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();write_new(a.output,summarize(a.campaign))
