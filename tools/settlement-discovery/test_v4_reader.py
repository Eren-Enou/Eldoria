import copy
import json
from pathlib import Path
import tempfile
import unittest

from v4_support import ROOT,load,canonical
from v4_reader import verify,choose,fixed_choices,credit
from v4_index import adapter
from v4_causal import analyze
from v4_qualify import gate


class IndependentDiscoveryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder=ROOT/'target/settlement-v4/preflight-v1/archives'
        cls.initial=load(cls.folder/'Investigate-Finite-64-initial.json.gz')
        cls.final=load(cls.folder/'Investigate-Finite-64-final.json.gz')

    def test_integer_boundaries_scope_ties_and_unchanged_nontravel(self):
        r=next(r for r in self.final['payload']['state']['history'] if 'Decision' in r['kind'])
        v=copy.deepcopy(r['kind']['Decision']['view']);own=v['own']
        v.update(tick=512,remaining=512,neighbors=[1],people=[],incoming=[])
        own.update(place=0,food=0,hunger=100,reserve_goal=2,beliefs=[{'place':0,'stock':0,'observed_at':512,'receipt':0},{'place':1,'stock':0,'observed_at':0,'receipt':1}])
        for age,expected in [(0,0),(63,0),(64,8),(319,56),(320,72),(511,104),(512,120),(9999,120)]:
            v['tick']=age;self.assertEqual(credit(v,1),expected)
        v['tick']=320;own['reserve_goal']=1
        self.assertEqual(choose(v,'Investigate')['selected'],'Wait')
        v['tick']=512;own['reserve_goal']=2
        old=fixed_choices(v);new=choose(v,'Investigate')
        self.assertEqual([c for c in old['candidates'] if c['action']=='Wait'],[c for c in new['candidates'] if c['action']=='Wait'])
        for field,value in [('food',1),('hunger',59)]:
            w=copy.deepcopy(v);w['own'][field]=value;self.assertEqual(credit(w,1),0)
        w=copy.deepcopy(v);w['remaining']=5;self.assertEqual(credit(w,1),0)
        w=copy.deepcopy(v);w['own']['beliefs'][0]['stock']=1;self.assertEqual(credit(w,1),0)
        w=copy.deepcopy(v);w['own']['beliefs'][1]['stock']=1;self.assertEqual(credit(w,1),0)
        reply=next(r['kind']['Decision']['view'] for r in self.final['payload']['state']['history'] if 'Decision' in r['kind'] and r['kind']['Decision']['view']['incoming'])
        self.assertEqual(choose(reply,'Investigate'),fixed_choices(reply))

    def test_all_native_choices_and_true_arrival_observation_chain(self):
        before=canonical(self.final);result=verify(self.initial,self.final)
        self.assertEqual(before,canonical(self.final))
        chain=analyze(self.final,result)
        self.assertGreater(chain['counts']['completed_investigative_travel'],0)
        self.assertEqual(chain['counts']['completed_investigative_travel'],chain['counts']['investigative_observed_arrivals'])
        for j in chain['journeys']:
            self.assertEqual(j['started']['due']-j['started']['start'],2)
            self.assertEqual(j['observations'][0]['cause'],j['arrival']['record'])

    def test_reject_registered_fault_categories(self):
        faults=['future_stock','future_observation_time','observer_ledger','partner_private','free_sensing','inflight_sensing','illegal_travel','duration','duplicate_food','admission','other_score','investigation_score','order','reference','checkpoint','policy','external_input']
        for fault in faults:
            with self.subTest(fault=fault):
                d=copy.deepcopy(self.final);state=d['payload']['state'];h=state['history']
                decision=next(r['kind']['Decision'] for r in h if 'Decision' in r['kind'])
                travel=next(r for r in h if 'Started' in r['kind'] and isinstance(r['kind']['Started']['commitment']['work'],dict) and 'Travel' in r['kind']['Started']['commitment']['work'])
                obs=next(r for r in h if 'Observation' in r['kind'])
                if fault=='future_stock':decision['view']['own']['beliefs'][0]['stock']+=99
                elif fault=='future_observation_time':decision['view']['own']['beliefs'][0]['observed_at']=decision['view']['tick']+1
                elif fault=='observer_ledger':decision['view']['environment']=copy.deepcopy(state['environment'])
                elif fault=='partner_private':
                    p=next(r['kind']['Decision']['view']['people'][0] for r in h if 'Decision' in r['kind'] and r['kind']['Decision']['view']['people']);p['food']=99
                elif fault=='free_sensing':obs['kind']['Observation']['belief']['observed_at']=obs['tick']-1
                elif fault=='inflight_sensing':
                    job=travel['kind']['Started']['commitment'];row=next(r for r in reversed(h) if r['tick']==job['start']+1)
                    row['actor']=job['participants'][0];row['cause']=None
                    row['kind']={'Observation':{'belief':{'place':job['place'],'stock':0,'observed_at':row['tick'],'receipt':row['id']}}}
                elif fault=='illegal_travel':travel['kind']['Started']['commitment']['work']['Travel']['to']=99
                elif fault=='duration':travel['kind']['Started']['commitment']['due']-=1
                elif fault=='duplicate_food':d['payload']['characters'][0]['food']+=1
                elif fault=='admission':travel['kind']['Started']['commitment']['participants'].append(999999)
                elif fault=='other_score':decision['choice']['candidates'][0]['terms']['rest']+=1;decision['choice']['candidates'][0]['score']+=1
                elif fault=='investigation_score':
                    c=next(c for r in h if 'Decision' in r['kind'] for c in r['kind']['Decision']['choice']['candidates'] if 'investigation' in c['terms']);c['terms']['investigation']+=1;c['score']+=1
                elif fault=='order':h[0],h[1]=h[1],h[0]
                elif fault=='reference':obs['kind']['Observation']['belief']['receipt']=len(h)+1
                elif fault=='checkpoint':d['schema']='eldoria-settlement-renewal-checkpoint/v1'
                elif fault=='policy':state['policy']='Fixed'
                elif fault=='external_input':state['environment']['sites']['1']['water']+=1
                with self.assertRaises((AssertionError,KeyError,ValueError)):verify(self.initial,d)

    def test_forgotten_episode_and_overwritten_observation_cannot_be_restored(self):
        initial=load(self.folder/'Investigate-Finite-1024-initial.json.gz')
        final=load(self.folder/'Investigate-Finite-1024-final.json.gz')
        for kind in ['episode','observation']:
            d=copy.deepcopy(final);h=d['payload']['state']['history']
            latest=next(r['kind']['Decision']['view'] for r in reversed(h) if 'Decision' in r['kind'] and len(r['kind']['Decision']['view']['own']['memories'])==16)
            own=latest['own'];actor=own['id']
            if kind=='episode':
                retained={m['receipt'] for m in own['memories']}
                old=next(m for r in h if 'Decision' in r['kind'] and r['actor']==actor for m in r['kind']['Decision']['view']['own']['memories'] if m['receipt'] not in retained)
                own['memories'][0]=copy.deepcopy(old)
            else:
                old=next(r['kind']['Observation']['belief'] for r in h if r['actor']==actor and 'Observation' in r['kind'])
                at=next(i for i,b in enumerate(own['beliefs']) if b['place']==old['place']);own['beliefs'][at]=copy.deepcopy(old)
            with self.assertRaises(AssertionError):verify(initial,d)

    def test_mode_world_keys_and_actor_privacy(self):
        idx=adapter();fixed=load(self.folder/'Fixed-Finite-64-final.json.gz')
        self.assertNotEqual(idx.world_key(fixed),idx.world_key(self.final))
        parent=ROOT/'target/settlement-v4/index-faults';parent.mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as tmp:
            db=Path(tmp)/'index.sqlite';idx.build(self.final,db);idx.verify(self.final,db)
            page=idx.page(db,actor=1001,limit=1000)
            self.assertTrue(all(r['record']['actor']==1001 for r in page['rows'] if 'Decision' in r['record']['kind']))
            self.assertTrue(all('Renewal' not in r['record']['kind'] for r in page['rows']))
            with self.assertRaises(AssertionError):idx.verify(fixed,db)

    def test_qualification_conjunction_blocks_a_single_missing_stratum(self):
        keys=['score_changed','legal_flip','flip_stale_wrong','flip_old_zero_correct','unknown_empty','high_opportunity_cost','contention','committed_boundaries','enough_food','observed_arrival_without_later_gather']
        worlds=[{'config':{'id':str(i),'environment':'Renewable' if i<6 else 'Finite'},'qualification':{'counts':dict.fromkeys(keys,1),'witnesses':{}}} for i in range(18)]
        self.assertTrue(gate(worlds)['GO'])
        worlds[0]['qualification']['counts']['flip_stale_wrong']=0
        self.assertFalse(gate(worlds)['GO'])


if __name__=='__main__':unittest.main()
