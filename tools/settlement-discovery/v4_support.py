"""V4 identities, exact envelopes, parent guards and no-overwrite evidence IO."""
import gzip
import importlib.util
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'tools/settlement-renewal'))
from support import canonical,sha,write_new,v2_text,replace_once,reverse_check

DOC=ROOT/'docs/development/settlement-v4'
BIN=ROOT/'target/settlement/release/eldoria-settlement-discovery.exe'
spec=importlib.util.spec_from_file_location('discovery_generator',ROOT/'products/settlement-discovery/generate.py')
generator=importlib.util.module_from_spec(spec);spec.loader.exec_module(generator)


def runtime():return generator.identity()[0]


def load(path):
    p=Path(path);data=p.read_bytes();raw=gzip.decompress(data) if p.suffix=='.gz' else data
    assert len(raw)<=256*1024**2
    value=json.loads(raw)
    assert set(value)=={'schema','rules','runtime','checksum','payload'}
    assert value['schema']=='eldoria-settlement-discovery-checkpoint/v1' and value['rules']=='eldoria-settlement-discovery-rules/v1'
    assert value['runtime']==runtime()
    assert value['checksum']==sha(canonical([value[k] for k in ['schema','rules','runtime','payload']]))
    assert value['payload']['state']['policy'] in ['Fixed','Investigate']
    return value


def snapshot():
    paths=list((ROOT/'products/settlement-discovery').rglob('*.rs'))
    paths += [ROOT/'products/settlement-discovery'/p for p in ['Cargo.toml','Cargo.lock','build.rs','generate.py']]
    paths += list(Path(__file__).parent.glob('*.py'))
    paths += [ROOT/p for p in ['docs/development/settlement-v4-design.md','docs/development/settlement-v4/matrix.json','docs/development/settlement-v4/parent-source.json','docs/development/settlement-v4/analysis-contract.md','docs/development/settlement-v4/.gitattributes','.gitattributes']]
    return {'schema':'settlement-v4-source-readers/v1','runtime':runtime(),'bindings_lf':{p.relative_to(ROOT).as_posix():sha(p.read_bytes().replace(b'\r\n',b'\n')) for p in sorted(set(paths))}}
