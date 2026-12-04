"""Published-matrix only, no-overwrite V3 campaign; no duplicate replay export."""
import argparse
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import time

from support import ROOT, canonical, sha, runtime, freeze_snapshot, load, write_new
from reader import verify
from index_adapter import adapter

DOC = ROOT / "docs/development/settlement-v3"
BIN = ROOT / "target/settlement/release/eldoria-settlement-renewal.exe"


def guard():
    frozen = json.loads((DOC / "runtime-freeze.json").read_bytes())
    assert frozen == freeze_snapshot(), "source/reader/registered-law drift"
    relative = "docs/development/settlement-v3/runtime-freeze.json"
    assert subprocess.check_output(["git", "show", "HEAD:"+relative], cwd=ROOT).replace(b"\r\n", b"\n") == (DOC / "runtime-freeze.json").read_bytes().replace(b"\r\n", b"\n")
    subprocess.run(["git", "merge-base", "--is-ancestor", "HEAD", "origin/main"], cwd=ROOT, check=True)
    assert json.loads(subprocess.check_output([str(BIN), "identity"])) == frozen["runtime"]
    return frozen


def budget(scratch, output):
    a = sum(p.stat().st_size for p in scratch.rglob("*") if p.is_file())
    b = sum(p.stat().st_size for p in output.rglob("*") if p.is_file())
    c = sum(p.stat().st_size for p in (ROOT / "target/settlement").rglob("*") if p.is_file())
    assert a <= 8*1024**3 and b <= 1024**3 and c <= 8*1024**3, "budget exceeded; outputs retained"
    assert shutil.disk_usage(scratch).free >= 20*1024**3, "free disk below20GiB"
    return {"scratch_bytes": a, "retained_bytes": b, "build_bytes": c}


def invoke(args, folder, label, data=None):
    start = time.perf_counter()
    with (folder/(label+".stdout.json")).open("xb") as out, (folder/(label+".stderr.log")).open("xb") as err:
        p = subprocess.run([str(BIN), *map(str,args)], input=data, stdout=out, stderr=err)
    row = {"args": list(map(str,args)), "exit":p.returncode, "seconds":time.perf_counter()-start}
    write_new(folder/(label+"-cost.json"),row)
    assert p.returncode == 0, "native failure; prefix/stderr preserved"
    return row


def archive(path, output, filename):
    raw=path.read_bytes()
    dest=output/filename
    with dest.open("xb") as stream:
        with gzip.GzipFile(filename="",fileobj=stream,mode="wb",mtime=0) as z:z.write(raw)
    assert gzip.decompress(dest.read_bytes()) == raw
    return {"file":filename,"raw_sha256":sha(raw),"gzip_sha256":sha(dest.read_bytes()),"raw_bytes":len(raw),"gzip_bytes":dest.stat().st_size}


def main(output,scratch):
    frozen=guard()
    matrix=json.loads((DOC/"matrix.json").read_bytes())
    assert len(matrix["worlds"])==36 and len({c["id"] for c in matrix["worlds"]})==36
    output.mkdir();scratch.mkdir();(scratch/"indices").mkdir()
    receipts=[]; controls={}; idx=adapter()
    write_new(output/"registration.json",{"runtime":frozen["runtime"],"freeze_sha256":sha((DOC/"runtime-freeze.json").read_bytes()),"matrix_sha256":sha((DOC/"matrix.json").read_bytes()),"source_revision":subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()})
    try:
        # The entire6-control gate precedes any newly productive profile.
        rows=sorted(matrix["worlds"],key=lambda c:0 if c["environment"]=="Finite" else 1)
        for ref in matrix["original_references"]:
            raw=gzip.decompress((ROOT/ref["checkpoints"]["final"]["file"]).read_bytes())
            assert sha(raw)==ref["checkpoints"]["final"]["raw_sha256"]
            folder=scratch/("legacy-"+ref["id"]);folder.mkdir()
            invoke(["legacy-replay","-"],folder,"replay",data=raw)
            del raw
        for row in rows:
            assert guard()==frozen
            budget(scratch,output)
            folder=scratch/row["id"];folder.mkdir()
            files={label:folder/(label+".json") for label in ["initial","middle","final"]}
            calls=[];archives={}
            calls.append(invoke(["init",files["initial"],"--environment",row["environment"],"--population",row["population"],"--seed",row["seed"],"--horizon",row["horizon"]],folder,"initial"))
            archives["initial"]=archive(files["initial"],output,row["id"]+"-initial.json.gz")
            calls.append(invoke(["run",files["initial"],"--ticks",row["split"],"--out",files["middle"]],folder,"middle"))
            archives["middle"]=archive(files["middle"],output,row["id"]+"-middle.json.gz")
            calls.append(invoke(["resume",files["middle"],"--ticks",row["horizon"]-row["split"],"--out",files["final"]],folder,"final"))
            archives["final"]=archive(files["final"],output,row["id"]+"-final.json.gz")
            calls.append(invoke(["replay",files["final"]],folder,"exact-fresh-replay"))
            first=load(files["initial"])
            verify(first,load(files["middle"]))
            final=load(files["final"])
            result=verify(first,final)
            raw_analysis=canonical(result)
            assert canonical(verify(first,final))==raw_analysis
            reference=next(r for r in matrix["original_references"] if r["config"]["population"]==row["population"] and r["config"]["seed"]==row["seed"])
            if row["environment"] in ["Finite","Exhausted","NoEnergy","NoWater"]:
                old=json.loads(gzip.decompress((ROOT/reference["checkpoints"]["final"]["file"]).read_bytes()))
                projected=json.loads(canonical(final["payload"]))
                projected["state"].pop("environment")
                assert canonical(projected)==canonical(old["payload"]),"nonproducing-control history/state drift"
                if row["environment"]=="Finite":controls[(row["population"],row["seed"])]=True
                del old,projected
            if row["environment"]!="Finite":assert len(controls)==6
            data_path=output/(row["id"]+"-analysis.json.gz")
            with data_path.open("xb") as f:
                with gzip.GzipFile(filename="",fileobj=f,mode="wb",mtime=0) as z:z.write(raw_analysis)
            db=scratch/"indices"/(row["id"]+".sqlite")
            idx.build(final,db);indexed=idx.verify(final,db)
            page=idx.page(db,actor=1001,limit=1000)
            assert all("Renewal" not in r["record"]["kind"] for r in page["rows"])
            receipt={"config":row,"runtime":frozen["runtime"],"archives":archives,"analysis_raw_sha256":sha(raw_analysis),"analysis_gzip_sha256":sha(data_path.read_bytes()),"exact_fresh_replay":True,"exact_resume":True,"independent_middle_final":True,"independent_repeat":True,"index":indexed,"index_bytes":db.stat().st_size,"index_sha256":sha(db.read_bytes()),"calls":calls}
            write_new(output/(row["id"]+"-receipt.json"),receipt)
            receipts.append(receipt)
            print(row["id"],"PASS produced",result["ecology"]["produced"],flush=True)
            del first,final,result,raw_analysis
            budget(scratch,output)
        assert len(receipts)==36 and len(controls)==6 and guard()==frozen
        write_new(output/"receipt.json",{"schema":"settlement-v3-campaign/v1","source":frozen,"legacy_replay_references":6,"finite_gate":6,"worlds":receipts,"budgets":budget(scratch,output),"source_unchanged":True})
    except Exception as e:
        write_new(output/"FAILED.json",{"error":repr(e),"completed":len(receipts),"all_prefixes_preserved":True,"implicit_resume":False})
        raise


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--output",type=Path,required=True);p.add_argument("--scratch",type=Path,required=True)
    a=p.parse_args();main(a.output,a.scratch)
