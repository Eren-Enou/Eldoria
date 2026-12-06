"""Published V4 matrix, isolated workers, complete Fixed gate published before treatment."""
import argparse
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

from v4_support import ROOT,DOC,BIN,canonical,sha,write_new,load,snapshot,runtime
from v4_reader import verify
from v4_index import adapter
from v4_causal import analyze
from v4_qualify import world as qualify_world,gate


def guard():
    frozen=json.loads((DOC/'source-freeze.json').read_bytes())
    assert frozen==snapshot(),'V4 source/registered-law drift'
    name='docs/development/settlement-v4/source-freeze.json'
    assert subprocess.check_output(['git','show','HEAD:'+name],cwd=ROOT).replace(b'\r\n',b'\n')==(DOC/'source-freeze.json').read_bytes().replace(b'\r\n',b'\n')
    subprocess.run(['git','merge-base','--is-ancestor','HEAD','origin/main'],cwd=ROOT,check=True)
    assert json.loads(subprocess.check_output([str(BIN),'identity']))==frozen['runtime']
    return frozen


def budget():
    def size(p):return sum(f.stat().st_size for f in p.rglob('*') if f.is_file())
    result={'scratch_bytes':size(ROOT/'target/settlement-v4'),'retained_bytes':size(DOC),'build_bytes':size(ROOT/'target/settlement')}
    assert result['scratch_bytes']<=8*1024**3 and result['retained_bytes']<=1024**3 and result['build_bytes']<=8*1024**3,result
    assert shutil.disk_usage(ROOT).free>=20*1024**3
    return result


def invoke(args,folder,label):
    begin=time.perf_counter()
    with (folder/(label+'.stdout.json')).open('xb') as out,(folder/(label+'.stderr.log')).open('xb') as err:
        p=subprocess.run([str(BIN),*map(str,args)],stdout=out,stderr=err)
    row={'args':list(map(str,args)),'exit':p.returncode,'seconds':time.perf_counter()-begin}
    write_new(folder/(label+'-cost.json'),row)
    assert p.returncode==0,'native failed; prefix/logs preserved'
    return row


def compressed(path,raw):
    with path.open('xb') as f:
        with gzip.GzipFile(filename='',fileobj=f,mode='wb',mtime=0) as z:z.write(raw)
    assert gzip.decompress(path.read_bytes())==raw
    return {'file':path.name,'raw_sha256':sha(raw),'gzip_sha256':sha(path.read_bytes()),'raw_bytes':len(raw),'gzip_bytes':path.stat().st_size}


def world(row,output,scratch,development=False):
    if not development:guard()
    folder=scratch/row['id'];folder.mkdir()
    files={k:folder/(k+'.json') for k in ['initial','middle','final']}
    calls=[];archives={}
    commands=[('initial',['init',files['initial'],'--policy',row['policy'],'--environment',row['environment'],'--population',row['population'],'--seed',row['seed'],'--horizon',row['horizon']]),
        ('middle',['run',files['initial'],'--ticks',row['split'],'--out',files['middle']]),
        ('final',['resume',files['middle'],'--ticks',row['horizon']-row['split'],'--out',files['final']])]
    for label,args in commands:
        calls.append(invoke(args,folder,label))
        archives[label]=compressed(output/(row['id']+'-'+label+'.json.gz'),files[label].read_bytes())
    calls.append(invoke(['replay',files['final']],folder,'exact-fresh-replay'))
    # Native execution is complete before loading any large Python history heap.
    expected=None
    if not development and row['policy']=='Fixed':
        matrix=json.loads((DOC/'matrix.json').read_bytes())
        ref=next(r for r in matrix['v3_references'] if r['config']['population']==row['population'] and r['config']['seed']==row['seed'] and r['config']['environment']==row['environment'])
        entry=ref['archives']['final'];raw=gzip.decompress((ROOT/'docs/development/settlement-v3/campaign-r1'/entry['file']).read_bytes())
        assert sha(raw)==entry['raw_sha256'];old=json.loads(raw);expected=sha(canonical(old['payload']));del old,raw
    first=load(files['initial']);verify(first,load(files['middle']))
    final=load(files['final']);state=final['payload']['state']
    assert state['config']=={k:row[k] for k in ['seed','population','horizon']} and state['policy']==row['policy'] and state['environment']['mode']==row['environment']
    result=verify(first,final);raw=canonical(result)
    assert canonical(verify(first,final))==raw
    if expected is not None:
        p=dict(final['payload']);p['state']=dict(p['state']);del p['state']['policy']
        assert sha(canonical(p))==expected,'Fixed parent history/state drift'
        del p
    analysis_entry=compressed(output/(row['id']+'-analysis.json.gz'),raw)
    causal=analyze(final,result);causal_entry=compressed(output/(row['id']+'-causal.json.gz'),canonical(causal))
    qualification=qualify_world(final,result) if row['policy']=='Fixed' else None
    idx=adapter();db=scratch/'indices'/(row['id']+'.sqlite');idx.build(final,db);indexed=idx.verify(final,db)
    page=idx.page(db,actor=1001,limit=1000)
    assert all('Renewal' not in r['record']['kind'] for r in page['rows'])
    assert all(r['record']['actor']==1001 for r in page['rows'] if 'Decision' in r['record']['kind'])
    receipt={'config':row,'runtime':runtime(),'archives':archives,'analysis':analysis_entry,'causal':causal_entry,'qualification':qualification,
        'exact_fresh_replay':True,'exact_resume':True,'independent_middle_final':True,'independent_repeat':True,'index':indexed,'index_bytes':db.stat().st_size,'index_sha256':sha(db.read_bytes()),
        'calls':calls,'fixed_parent_projection_exact':expected is not None,'process_isolated':True}
    write_new(output/(row['id']+'-receipt.json'),receipt)
    print(row['id'],'PASS produced',result['ecology']['produced'],'investigative arrivals',causal['counts'].get('completed_investigative_travel',0),flush=True)


def worker(args,scratch,label):
    with (scratch/(label+'-worker.stdout.log')).open('xb') as out,(scratch/(label+'-worker.stderr.log')).open('xb') as err:
        p=subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),*map(str,args)],stdout=out,stderr=err)
    assert p.returncode==0,(label,p.returncode,'worker failure; no implicit resume')
    print((scratch/(label+'-worker.stdout.log')).read_text(encoding='utf-8').strip(),flush=True)


def campaign(phase,output,scratch):
    output=output.resolve();scratch=scratch.resolve()
    assert DOC.resolve() in output.parents and (ROOT/'target/settlement-v4').resolve() in scratch.parents,'unsupported budget tree'
    frozen=guard();matrix=json.loads((DOC/'matrix.json').read_bytes());assert len(matrix['worlds'])==36
    rows=[r for r in matrix['worlds'] if r['policy']==phase];assert len(rows)==18
    receipts=[]
    if phase=='Fixed':
        output.mkdir();scratch.mkdir();(scratch/'indices').mkdir()
        write_new(output/'registration.json',{'runtime':frozen['runtime'],'source_revision':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'freeze_sha256':sha((DOC/'source-freeze.json').read_bytes()),'matrix_sha256':sha((DOC/'matrix.json').read_bytes())})
    else:
        assert not (output/'FAILED.json').exists()
        for filename in ['fixed-receipt.json','qualification.json']:
            name=(output/filename).relative_to(ROOT).as_posix()
            assert subprocess.check_output(['git','show','HEAD:'+name],cwd=ROOT).replace(b'\r\n',b'\n')==(output/filename).read_bytes().replace(b'\r\n',b'\n'),'Fixed gate must be published'
        assert json.loads((output/'qualification.json').read_bytes())['GO'],'NO-GO blocks treatment'
        fixed=json.loads((output/'fixed-receipt.json').read_bytes());assert fixed['source']==frozen and len(fixed['worlds'])==18
        receipts=fixed['worlds']
        assert not any((scratch/r['id']).exists() for r in rows),'no implicit treatment resume'
    try:
        for row in rows:
            guard();budget()
            worker(['worker','--id',row['id'],'--output',output,'--scratch',scratch],scratch,row['id'])
            receipts.append(json.loads((output/(row['id']+'-receipt.json')).read_bytes()));budget()
        assert guard()==frozen
        if phase=='Fixed':
            write_new(output/'fixed-receipt.json',{'schema':'settlement-v4-fixed-campaign/v1','source':frozen,'worlds':receipts,'budgets':budget()})
            qualification=gate(receipts);write_new(output/'qualification.json',qualification)
            if not qualification['GO']:write_new(output/'NO-GO.json',{'reason':'registered Fixed coverage insufficient','treatment_executed':False,'all_prefixes_preserved':True})
            print('Fixed qualification','GO; publication required before treatment' if qualification['GO'] else 'NO-GO; stop',flush=True)
        else:
            assert len(receipts)==36
            write_new(output/'receipt.json',{'schema':'settlement-v4-campaign/v1','source':frozen,'worlds':receipts,'fixed_gate_published_before_treatment':True,'source_unchanged':True,'budgets':budget()})
    except Exception as e:
        write_new(output/'FAILED.json',{'error':repr(e),'phase':phase,'completed_receipts':len(receipts),'implicit_resume':False,'all_prefixes_preserved':True})
        raise


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('phase',choices=['Fixed','Investigate','worker','fixture']);p.add_argument('--output',type=Path,required=True);p.add_argument('--scratch',type=Path,required=True);p.add_argument('--id');a=p.parse_args()
    if a.phase in ['Fixed','Investigate']:campaign(a.phase,a.output,a.scratch)
    elif a.phase=='worker':world(next(r for r in json.loads((DOC/'matrix.json').read_bytes())['worlds'] if r['id']==a.id),a.output,a.scratch)
    else:
        policy,environment,horizon=a.id.split('-');horizon=int(horizon)
        assert policy in ['Fixed','Investigate'] and environment in ['Finite','Limited','Renewable'] and horizon in [64,1024]
        world({'id':a.id,'policy':policy,'environment':environment,'horizon':horizon,'population':8,'seed':1,'split':9 if horizon==64 else 513},a.output,a.scratch,development=True)
