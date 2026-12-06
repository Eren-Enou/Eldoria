"""Independent strict coverage review; preserve frozen original counter/source."""
import argparse
import gzip
import json
from pathlib import Path
import sys
import subprocess

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/settlement-discovery'))
from v4_support import DOC,canonical,sha,write_new
from v4_reader import choose
from v4_campaign import guard


def losing_investigations(choice):
    return [c for c in choice['candidates'] if c['terms'].get('investigation',0)>0 and c['action']!=choice['selected']]


def review_guard():
    path=DOC/'strict-review-freeze.json';frozen=json.loads(path.read_bytes())
    for name,h in frozen['bindings_lf'].items():assert sha((ROOT/name).read_bytes().replace(b'\r\n',b'\n'))==h,name
    assert subprocess.check_output(['git','show','HEAD:'+path.relative_to(ROOT).as_posix()],cwd=ROOT).replace(b'\r\n',b'\n')==path.read_bytes().replace(b'\r\n',b'\n'),'strict review source must be published'
    return sha(path.read_bytes())


def review(folder):
    guard();review_source=review_guard();fixed=json.loads((folder/'fixed-receipt.json').read_bytes())
    original=json.loads((folder/'qualification.json').read_bytes());assert len(fixed['worlds'])==18
    rows=[]
    for w in fixed['worlds']:
        entry=w['archives']['final'];raw=gzip.decompress((folder/entry['file']).read_bytes())
        assert sha(raw)==entry['raw_sha256'];final=json.loads(raw);del raw
        assert final['payload']['state']['policy']=='Fixed'
        strict=0;already_winning_only=0;witness=None
        for r in final['payload']['state']['history']:
            if 'Decision' not in r['kind']:continue
            alt=choose(r['kind']['Decision']['view'],'Investigate')
            changed=[c for c in alt['candidates'] if c['terms'].get('investigation',0)>0]
            losses=losing_investigations(alt)
            if losses:
                strict+=1
                if witness is None:witness={'record':r['id'],'tick':r['tick'],'actor':r['actor'],'actual_fixed':r['kind']['Decision']['choice']['selected'],'investigate_selected':alt['selected'],'losing_travel_candidates':losses}
            elif changed:already_winning_only+=1
        rows.append({'config':w['config'],'strict_losing_investigation_decisions':strict,'credited_winner_only_decisions':already_winning_only,'witness':witness,'fixed_checkpoint_raw_sha256':entry['raw_sha256']})
        del final
        print(w['config']['id'],'strict losing credit',strict,flush=True)
    total=sum(r['strict_losing_investigation_decisions'] for r in rows)
    return {'schema':'settlement-v4-strict-fixed-review/v1','GO':original['GO'] and total>0,'original_gate_GO':original['GO'],
        'strict_high_opportunity_cost_count':total,'worlds':rows,'review_source_sha256':review_source,'original_qualification_sha256':sha((folder/'qualification.json').read_bytes()),
        'meaning':'Registered criterion4 requires at least one positive-credit Travel candidate losing to another selected action; a credited winner alone is excluded. Other conjunctive criteria remain original and unchanged. No parameter, matrix, threshold or original frozen source changes. Both original gate and strict review must pass and be published before treatment.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('folder',type=Path);p.add_argument('--output',type=Path,required=True);a=p.parse_args();write_new(a.output,review(a.folder))
