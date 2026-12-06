"""Read-only final custody/source/matrix verification; no simulation execution."""
import gzip
import json
import subprocess
from v4_support import ROOT,DOC,sha,write_new,snapshot
from v4_campaign import guard,budget
from diagnose import source_guard


def verify():
    frozen=guard();folder=DOC/'campaign';receipt=json.loads((folder/'receipt.json').read_bytes())
    assert receipt['source']==frozen and receipt['source_unchanged'] and len(receipt['worlds'])==36
    assert json.loads((folder/'qualification.json').read_bytes())['GO']
    assert not (folder/'FAILED.json').exists() and not (folder/'NO-GO.json').exists()
    matrix=json.loads((DOC/'matrix.json').read_bytes());raws=0;fixed=0
    for w in receipt['worlds']:
        cid=w['config']['id'];assert w['config']==next(r for r in matrix['worlds'] if r['id']==cid)
        assert w==json.loads((folder/(cid+'-receipt.json')).read_bytes())
        assert all(w[k] for k in ['exact_fresh_replay','exact_resume','independent_middle_final','independent_repeat','process_isolated'])
        assert len(w['calls'])==4 and all(c['exit']==0 for c in w['calls'])
        for entry in [*w['archives'].values(),w['analysis'],w['causal']]:
            data=(folder/entry['file']).read_bytes();raw=gzip.decompress(data)
            assert len(data)==entry['gzip_bytes'] and sha(data)==entry['gzip_sha256']
            assert len(raw)==entry['raw_bytes'] and sha(raw)==entry['raw_sha256']
            raws+=1
        db=ROOT/'target/settlement-v4/campaign/indices'/(cid+'.sqlite')
        assert db.stat().st_size==w['index_bytes'] and sha(db.read_bytes())==w['index_sha256']
        if w['config']['policy']=='Fixed':assert w['fixed_parent_projection_exact'];fixed+=1
    assert raws==180 and fixed==18
    old=source_guard()
    paths=['src','examples','experiments','prototypes','products/settlement','products/settlement-renewal','products/settlement-observer','tools/settlement-analysis','tools/settlement-renewal','tools/settlement-renewal-r1','Cargo.toml','Cargo.lock','AGENTS.md','.gitattributes']
    assert not subprocess.check_output(['git','diff',matrix['baseline'],'--',*paths],cwd=ROOT),'old product/research drift'
    h=json.loads((ROOT/'target/storage-cleanup/audit-final.json').read_bytes())['preserved']
    prefixes=('target/workbench-runs/','target/recovery-validation/','target/persistent-C1-process-','target/material-process-','target/persistent-world-validation/','target/persistent-C1-cli-demo-','target/observer-notebook-smoke/','target/observer-ui-smoke/','target/settlement-acceptance-','target/settlement-probe-')
    count=0
    for name,v in h.items():
        if name.startswith(prefixes) or name.endswith('.cbor') or name.endswith('/journal.jsonl') or '/notebooks/' in name:
            s=(ROOT/name).stat();assert [s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_nlink]==v['identity'],name
            count+=1
    assert count>=13680
    return {'schema':'settlement-v4-delivery-custody/v1','source':frozen,'worlds':36,'fixed_parent_projections':18,'checkpoint_raw_gzip_hashes':108,
        'analysis_raw_gzip_hashes':36,'causal_raw_gzip_hashes':36,'index_hashes':36,'preserved_v3_bindings':old,'old_world_notebook_metadata_unchanged':count,
        'protected_original_git_diff_empty':True,'budgets':budget(),'no_cleanup':True}


if __name__=='__main__':
    result=verify();write_new(DOC/'delivery-custody.json',result);print(json.dumps({k:v for k,v in result.items() if k!='source'},indent=2))
