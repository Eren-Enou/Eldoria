"""Enforce published original AND independently strict coverage before treatment."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
from qualification_review import ROOT,DOC,sha,guard,review_guard


def run(output,scratch,review):
    guard();source=review_guard()
    r=json.loads(review.read_bytes())
    assert r['GO'] and r['original_gate_GO'] and r['strict_high_opportunity_cost_count']>0,'NO-GO blocks treatment'
    assert r['review_source_sha256']==source
    assert r['original_qualification_sha256']==sha((output/'qualification.json').read_bytes())
    assert subprocess.check_output(['git','show','HEAD:'+review.relative_to(ROOT).as_posix()],cwd=ROOT).replace(b'\r\n',b'\n')==review.read_bytes().replace(b'\r\n',b'\n'),'strict review results must be published'
    fixed=json.loads((output/'fixed-receipt.json').read_bytes())['worlds']
    assert len(r['worlds'])==len(fixed)==18
    for w in r['worlds']:
        original=next(f for f in fixed if f['config']==w['config'])
        assert original['archives']['final']['raw_sha256']==w['fixed_checkpoint_raw_sha256']
    command=[sys.executable,'-B',str(ROOT/'tools/settlement-discovery/v4_campaign.py'),'Investigate','--output',str(output),'--scratch',str(scratch)]
    return subprocess.run(command,cwd=ROOT).returncode


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,default=DOC/'campaign');p.add_argument('--scratch',type=Path,default=ROOT/'target/settlement-v4/campaign');p.add_argument('--review',type=Path,default=DOC/'campaign/strict-review.json');a=p.parse_args()
    raise SystemExit(run(a.output.resolve(),a.scratch.resolve(),a.review.resolve()))
