"""Post hoc read-only distinction of pursuit, admitted attempts and successful work.

Frozen causal 'visit_without_gather' means no successful gather completion. This
audit makes attempts and abstention explicit; it changes no registered endpoint.
"""
import argparse
import collections
import gzip
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/settlement-discovery'))
from v4_support import DOC,sha,write_new
from v4_campaign import guard


def audit(w):
    folder=DOC/'campaign';e=w['archives']['final'];raw=gzip.decompress((folder/e['file']).read_bytes());assert sha(raw)==e['raw_sha256']
    packet=json.loads(raw);del raw
    causal=json.loads(gzip.decompress((folder/w['causal']['file']).read_bytes()))
    by_decision={j['decision']:j for j in causal['journeys']}
    active={};jobs={};visits={}
    for r in packet['payload']['state']['history']:
        k=r['kind'];actor=r['actor']
        if 'Decision' in k:
            d=k['Decision'];selected=d['choice']['selected']
            if isinstance(selected,dict) and 'Travel' in selected:active.pop(actor,None)
            v=active.get(actor)
            if v is not None:
                if any(c['action']=='Gather' for c in d['choice']['candidates']):v['gather_candidate_decisions']+=1
                if selected=='Gather':v['selected_solo_gather']+=1
                if isinstance(selected,dict) and 'Invite' in selected and selected['Invite']['kind']=='GatherTogether':v['selected_joint_gather_proposals']+=1
        elif 'Started' in k:
            j=k['Started']['commitment'];jobs[j['id']]=j
            if j['work'] in ['Gather','JointGather']:
                for p in j['participants']:
                    if p in active:
                        v=active[p];v['admitted_gather_jobs']+=1
                        if v['first_attempt'] is None:v['first_attempt']={'record':r['id'],'tick':r['tick'],'job':j['id'],'cause':j['cause'],'work':j['work']}
        elif 'Finished' in k:
            f=k['Finished'];j=jobs[f['commitment']]
            if isinstance(j['work'],dict) and 'Travel' in j['work']:
                trip=by_decision[j['cause']]
                if trip['investigative']:
                    v={'decision':trip['decision'],'actor':actor,'arrival':r['id'],'arrival_tick':r['tick'],'initial_observation':trip['observations'][0],
                        'gather_candidate_decisions':0,'selected_solo_gather':0,'selected_joint_gather_proposals':0,'admitted_gather_jobs':0,'successful_gather_jobs':0,'failed_gather_jobs':0,'first_attempt':None}
                    active[actor]=v;visits[trip['decision']]=v
            elif j['work'] in ['Gather','JointGather']:
                for p in j['participants']:
                    if p in active:
                        v=active[p]
                        if f['outcome']=='depleted':v['failed_gather_jobs']+=1
                        else:
                            assert f['outcome'] in ['gathered','gathered_together'];v['successful_gather_jobs']+=1
    counts=collections.Counter()
    for v in visits.values():
        group='positive' if v['initial_observation']['stock']>0 else 'empty'
        counts[group+'_arrivals']+=1
        counts[group+'_visits_with_gather_candidate']+=v['gather_candidate_decisions']>0
        counts[group+'_visits_with_solo_or_joint_pursuit']+=v['selected_solo_gather']+v['selected_joint_gather_proposals']>0 or v['admitted_gather_jobs']>0
        counts[group+'_visits_with_admitted_gather']+=v['admitted_gather_jobs']>0
        counts[group+'_visits_with_successful_gather']+=v['successful_gather_jobs']>0
        counts[group+'_visits_with_failed_gather']+=v['failed_gather_jobs']>0
        counts[group+'_visits_without_success_but_with_attempt']+=v['successful_gather_jobs']==0 and v['admitted_gather_jobs']>0
        counts[group+'_visits_without_admitted_attempt']+=v['admitted_gather_jobs']==0
    return {'config':w['config'],'checkpoint_raw_sha256':e['raw_sha256'],'counts':dict(counts),'visits':list(visits.values())}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--case');a=p.parse_args();folder=DOC/'visit-audit'
    receipt=json.loads((DOC/'campaign/receipt.json').read_bytes())
    if a.case:
        w=next(w for w in receipt['worlds'] if w['config']['id']==a.case)
        write_new(folder/(a.case+'.json'),audit(w))
    else:
        guard();folder.mkdir();rows=[];groups={}
        for w in receipt['worlds']:
            if w['config']['policy']!='Investigate':continue
            subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),'--case',w['config']['id']],check=True)
            row=json.loads((folder/(w['config']['id']+'.json')).read_bytes());rows.append(row)
            groups.setdefault(w['config']['environment'],collections.Counter()).update(row['counts'])
        write_new(folder/'receipt.json',{'schema':'settlement-v4-posthoc-visit-audit/v1','scope':'Post hoc descriptive audit, not a new treatment, gate, policy or preregistered endpoint. All18 treatment worlds included. Visits end on next selected Travel. Gather proposals, admitted jobs and successful completions differ; frozen causal output remains exact.','groups':{k:dict(v) for k,v in groups.items()},'worlds':rows})
        print(json.dumps({k:dict(v) for k,v in groups.items()},indent=2))
