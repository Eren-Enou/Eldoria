"""Compose frozen V3 source transport with separately counted V4 policy/version seams."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]


def sha(data):
    return hashlib.sha256(data).hexdigest()


def identity():
    parent = json.loads((ROOT/'docs/development/settlement-v4/parent-source.json').read_bytes())
    for name, expected in parent['bindings_lf'].items():
        assert sha((ROOT/name).read_bytes().replace(b'\r\n',b'\n')) == expected, name
    files = ['Cargo.toml','Cargo.lock','build.rs','generate.py','src/lib.rs','src/main.rs','src/discovery.rs']
    bindings={str((HERE/p).relative_to(ROOT)).replace('\\','/'):sha((HERE/p).read_bytes().replace(b'\r\n',b'\n')) for p in files}
    payload={'parent_runtime':parent['runtime'],'parent_bindings_lf':parent['bindings_lf'],'bindings_lf':bindings}
    return sha(json.dumps(payload,sort_keys=True,separators=(',',':')).encode()), payload


def generate(out):
    source, bindings=identity()
    spec=importlib.util.spec_from_file_location('frozen_v3_generator',ROOT/'products/settlement-renewal/generate.py')
    parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
    with contextlib.redirect_stdout(io.StringIO()):parent.generate(out)
    old_transport=json.loads((out/'transport.json').read_bytes())
    changes=[]
    for module in ['model','runtime','storage','observer']:
        original=(out/(module+'.rs')).read_text(encoding='utf-8');text=original;edits=[]
        def change(old,new):
            nonlocal text
            assert text.count(old)==1,(module,old)
            text=text.replace(old,new);edits.append((old,new))
        if module=='model':
            change('"eldoria-settlement-renewal-rules/v1"','"eldoria-settlement-discovery-rules/v1"')
            change('pub struct State {','pub struct State {\n    pub policy: crate::discovery::Mode,')
        elif module=='runtime':
            change('use crate::{\n    model::*,\n    policy::{Controller, Utility},\n};','use crate::model::*;')
            change('use bevy_ecs::', '#[cfg(test)]\nuse crate::policy::{Controller, Utility};\nuse bevy_ecs::')
            change('state: State {','state: State {\n                policy: crate::discovery::Mode::Fixed,')
            change('let choice = Utility.decide(&input);','let choice = crate::discovery::decide(state.policy, &input);')
            change('controller: Utility.identity().into(),','controller: crate::discovery::identity(state.policy).into(),')
            change('controller != Utility.identity()','controller != crate::discovery::identity(state.policy)')
            change('*choice != Utility.decide(view)','*choice != crate::discovery::decide(state.policy, view)')
        elif module=='storage':
            change('"eldoria-settlement-renewal-checkpoint/v1"','"eldoria-settlement-discovery-checkpoint/v1"')
        else:
            change('pub struct Snapshot {','pub struct Snapshot {\n    pub policy: crate::discovery::Mode,')
            change('    Snapshot {','    Snapshot {\n        policy: state.policy,')
            change('"eldoria-settlement-observer/v1"','"eldoria-settlement-discovery-observer/v1"')
        reverse=text
        for old,new in reversed(edits):
            assert reverse.count(new)==1,(module,new,reverse.count(new))
            reverse=reverse.replace(new,old)
        assert reverse==original
        (out/(module+'.rs')).write_text(text,encoding='utf-8',newline='\n')
        changes.append({'module':module,'substitutions':len(edits),'reverse_exact':True,'parent_generated_lf_sha256':sha(original.encode()),'generated_lf_sha256':sha(text.encode())})
    (out/'transport-v4.json').write_text(json.dumps({'runtime':source,'bindings':bindings,'parent_transport':old_transport,'transports':changes},indent=2),encoding='utf-8')
    print(source)


if __name__=='__main__':generate(Path(os.environ['OUT_DIR']).resolve())
