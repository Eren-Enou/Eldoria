"""Explicitly labelled small development fixtures, not registered2048 treatment."""
import argparse
import json
from pathlib import Path
from v4_support import ROOT,DOC,runtime,write_new
from v4_campaign import worker


def run(directory):
    directory.mkdir();output=directory/'archives';output.mkdir();scratch=directory/'scratch';scratch.mkdir();(scratch/'indices').mkdir()
    ids=[p+'-'+e+'-64' for e in ['Finite','Limited','Renewable'] for p in ['Fixed','Investigate']]
    ids+=['Fixed-Finite-1024','Investigate-Finite-1024']
    rows=[]
    for cid in ids:
        worker(['fixture','--id',cid,'--output',output,'--scratch',scratch],scratch,cid)
        rows.append(json.loads((output/(cid+'-receipt.json')).read_bytes()))
    write_new(directory/'receipt.json',{'schema':'settlement-v4-development-fixtures/v1','runtime':runtime(),'scope':'six64-tick and two1024-tick development worlds, no registered2048 treatment','worlds':rows})


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('directory',type=Path);a=p.parse_args();run(a.directory)
